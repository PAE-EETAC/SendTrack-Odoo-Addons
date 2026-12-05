import json
from datetime import datetime
from odoo import http, fields
from odoo.http import request
from .jwt_auth import jwt_required, validate_token
from ..models.recurring_shipment import WEEKDAY_MAP


class RecurringShipmentApiController(http.Controller):

    def _get_company_partner_ids(self, partner):
        commercial = partner.commercial_partner_id or partner
        if commercial.is_company:
            return request.env['res.partner'].sudo().search([
                '|', ('id', '=', commercial.id), ('parent_id', '=', commercial.id)
            ]).ids
        return [partner.id]

    def _resolve_receiver_company(self, payload, default_partner):
        partner_model = request.env['res.partner'].sudo()
        users_model = request.env['res.users'].sudo()

        def _to_company(p):
            if not p:
                return None
            return p.commercial_partner_id if (p.commercial_partner_id and p.commercial_partner_id.is_company) else p

        receiver_id = payload.get('receiver_id')
        if receiver_id:
            rec = partner_model.browse(int(receiver_id))
            if rec.exists():
                return _to_company(rec)

        receiver_name = (payload.get('receiver_name') or '').strip()
        receiver_email = (payload.get('receiver_email') or '').strip()
        receiver_phone = (payload.get('receiver_phone') or '').strip()
        delivery_address = (payload.get('delivery_address') or '').strip()

        if receiver_email:
            user = users_model.search([
                '|', ('login', '=ilike', receiver_email), ('email', '=ilike', receiver_email)
            ], limit=1)
            if user and user.partner_id:
                return _to_company(user.partner_id)

            existing = partner_model.search([('email', '=ilike', receiver_email)], limit=1)
            if existing:
                return _to_company(existing)

        if receiver_name:
            existing_company = partner_model.search([
                ('is_company', '=', True),
                ('name', '=ilike', receiver_name),
            ], limit=1)
            if existing_company:
                return existing_company

            existing_any = partner_model.search([('name', '=ilike', receiver_name)], limit=1)
            if existing_any:
                return _to_company(existing_any)

            return partner_model.create({
                'name': receiver_name,
                'email': receiver_email or False,
                'phone': receiver_phone or False,
                'street': delivery_address or False,
                'is_company': True,
                'company_type': 'company',
            })

        return default_partner

    def _serialize_plan_for_caller(self, plan, caller_partner_ids, include_shipments=False):
        data = plan.to_dict(include_shipments=include_shipments)
        is_receiver = (plan.receiver_id.id in caller_partner_ids) and (plan.sender_id.id not in caller_partner_ids)
        data['role'] = 'receiver' if is_receiver else 'sender'
        return data

    @http.route('/api/shipments/recurring', type='http', auth='public', methods=['POST'], csrf=False)
    @jwt_required
    def create_recurring_shipment(self, **kwargs):
        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        product_id = payload.get('product_id')
        price_unit = payload.get('price_unit')
        quantity = payload.get('quantity', 1.0)
        weight = payload.get('weight', 1.0)
        delivery_address = (payload.get('delivery_address') or '').strip()
        notes = payload.get('notes', '')
        confirm_sale = payload.get('confirm_sale', True)

        recurrence_type = payload.get('recurrence_type', 'interval')
        interval_count = int(payload.get('interval_count', 1))
        interval_unit = payload.get('interval_unit', 'weeks')
        weekdays_raw = payload.get('weekdays', [])
        time_slot = (payload.get('time_slot') or 'morning').strip().lower()
        start_date_str = payload.get('start_date')
        end_date_str = payload.get('end_date')
        max_occurrences = int(payload.get('max_occurrences', 0) or 0)

        if not product_id or price_unit is None:
            return request.make_json_response({'error': 'Fields product_id and price_unit are required'}, status=400)

        if time_slot not in ('morning', 'afternoon'):
            return request.make_json_response({'error': 'time_slot must be morning or afternoon'}, status=400)

        if recurrence_type not in ('interval', 'weekly_days'):
            return request.make_json_response({'error': 'recurrence_type must be interval or weekly_days'}, status=400)

        if recurrence_type == 'interval' and interval_unit not in ('days', 'weeks', 'months'):
            return request.make_json_response({'error': 'interval_unit must be days, weeks or months'}, status=400)

        weekdays_clean = []
        if isinstance(weekdays_raw, str):
            weekdays_raw = [x.strip() for x in weekdays_raw.split(',') if x.strip()]
        if isinstance(weekdays_raw, list):
            weekdays_clean = [w.lower().strip() for w in weekdays_raw if str(w).lower().strip() in WEEKDAY_MAP]

        if recurrence_type == 'weekly_days' and not weekdays_clean:
            return request.make_json_response({
                'error': 'Debes seleccionar al menos un día de la semana (mon, tue, wed, thu, fri, sat, sun)'
            }, status=400)

        try:
            quantity = float(quantity)
            price_unit = float(price_unit)
            weight = float(weight)
        except (ValueError, TypeError):
            return request.make_json_response({'error': 'quantity, price_unit and weight must be numeric'}, status=400)

        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        customer_partner_id = int(token_data.get('partner_id'))

        partner_model = request.env['res.partner'].sudo()
        customer = partner_model.browse(customer_partner_id)
        if not customer.exists():
            return request.make_json_response({'error': 'Customer partner not found'}, status=404)

        company_partner = customer.commercial_partner_id if customer.commercial_partner_id.is_company else customer
        caller_partner_ids = self._get_company_partner_ids(customer)

        if not delivery_address:
            delivery_address = company_partner.street or customer.street
            if not delivery_address:
                return request.make_json_response({'error': 'delivery_address is required'}, status=400)

        product = request.env['product.product'].sudo().browse(int(product_id))
        if not product.exists():
            return request.make_json_response({'error': 'Product not found'}, status=404)

        has_external_receiver = bool(
            (payload.get('receiver_name') or '').strip()
            or (payload.get('receiver_email') or '').strip()
            or payload.get('receiver_id')
        )
        if has_external_receiver:
            sender = company_partner
            receiver = self._resolve_receiver_company(payload, customer)
        else:
            sender_id = payload.get('sender_id')
            if sender_id:
                sender = partner_model.browse(int(sender_id))
                if not sender.exists():
                    return request.make_json_response({'error': 'Sender partner not found'}, status=404)
            else:
                odoo_company = request.env['res.company'].sudo().search([], order='id asc', limit=1)
                sender = odoo_company.partner_id if odoo_company and odoo_company.partner_id else partner_model.search([], limit=1)
            receiver = company_partner

        today = fields.Date.context_today(request.env['sendtrack.recurring.shipment'])
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else today
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else False
        except ValueError:
            return request.make_json_response({'error': 'Dates must use YYYY-MM-DD format'}, status=400)

        if end_date and end_date < start_date:
            return request.make_json_response({'error': 'end_date cannot be earlier than start_date'}, status=400)

        try:
            # Se crea en estado pending_approval: no aparece en Odoo ni genera envíos hasta aceptación del receptor
            plan = request.env['sendtrack.recurring.shipment'].sudo().create({
                'partner_id': customer.id,
                'company_partner_id': company_partner.id,
                'sender_id': sender.id,
                'receiver_id': receiver.id,
                'delivery_address': delivery_address,
                'weight': weight,
                'notes': notes,
                'product_id': product.id,
                'price_unit': price_unit,
                'quantity': quantity,
                'confirm_sale': bool(confirm_sale),
                'recurrence_type': recurrence_type,
                'interval_count': max(1, interval_count),
                'interval_unit': interval_unit,
                'weekdays': ','.join(weekdays_clean) if weekdays_clean else False,
                'time_slot': time_slot,
                'start_date': start_date,
                'end_date': end_date,
                'max_occurrences': max_occurrences,
                'state': 'pending_approval',
                'next_run_date': False,
            })

            result = self._serialize_plan_for_caller(plan, caller_partner_ids, include_shipments=True)
            return request.make_json_response(result, status=201)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/shipments/recurring/me', type='http', auth='public', methods=['GET'], csrf=False)
    @jwt_required
    def get_my_recurring_shipments(self, **kwargs):
        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        partner_id = int(token_data.get('partner_id'))

        partner = request.env['res.partner'].sudo().browse(partner_id)
        partner_ids = self._get_company_partner_ids(partner)

        try:
            plans = request.env['sendtrack.recurring.shipment'].sudo().search([
                '|', '|', '|',
                ('partner_id', 'in', partner_ids),
                ('company_partner_id', 'in', partner_ids),
                ('sender_id', 'in', partner_ids),
                ('receiver_id', 'in', partner_ids),
            ], order='create_date desc')
            result = [self._serialize_plan_for_caller(p, partner_ids) for p in plans]
            return request.make_json_response(result, status=200)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/shipments/recurring/<int:recurring_id>', type='http', auth='public', methods=['GET', 'PUT', 'DELETE'], csrf=False)
    @jwt_required
    def manage_recurring_shipment(self, recurring_id, **kwargs):
        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        partner_id = int(token_data.get('partner_id'))
        user_id = int(token_data.get('user_id'))

        plan = request.env['sendtrack.recurring.shipment'].sudo().browse(recurring_id)
        if not plan.exists():
            return request.make_json_response({'error': 'Recurring shipment plan not found'}, status=404)

        user = request.env['res.users'].sudo().browse(user_id)
        partner = request.env['res.partner'].sudo().browse(partner_id)
        allowed_ids = self._get_company_partner_ids(partner)
        is_admin = user.has_group('base.group_system')

        is_linked = (
            plan.partner_id.id in allowed_ids
            or (plan.company_partner_id and plan.company_partner_id.id in allowed_ids)
            or plan.sender_id.id in allowed_ids
            or plan.receiver_id.id in allowed_ids
        )
        if not is_admin and not is_linked:
            return request.make_json_response({'error': 'Forbidden'}, status=403)

        if request.httprequest.method == 'GET':
            return request.make_json_response(
                self._serialize_plan_for_caller(plan, allowed_ids, include_shipments=True),
                status=200
            )

        if request.httprequest.method == 'DELETE':
            plan.write({'state': 'cancelled', 'next_run_date': False})
            return request.make_json_response(self._serialize_plan_for_caller(plan, allowed_ids), status=200)

        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        vals = {}
        if 'state' in payload and payload['state'] in ('active', 'paused', 'cancelled'):
            if plan.state == 'pending_approval' and payload['state'] == 'active':
                return request.make_json_response({
                    'error': 'El plan debe ser confirmado primero por la empresa receptora'
                }, status=400)
            vals['state'] = payload['state']
            if payload['state'] == 'cancelled':
                vals['next_run_date'] = False
            elif payload['state'] == 'active' and not plan.next_run_date:
                vals['next_run_date'] = plan._compute_initial_run_date()

        if 'delivery_address' in payload and payload['delivery_address']:
            vals['delivery_address'] = payload['delivery_address']
        if 'notes' in payload:
            vals['notes'] = payload['notes']
        if 'weight' in payload:
            vals['weight'] = float(payload['weight'])
        if 'time_slot' in payload and payload['time_slot'] in ('morning', 'afternoon'):
            vals['time_slot'] = payload['time_slot']
        if 'interval_count' in payload:
            vals['interval_count'] = max(1, int(payload['interval_count']))
        if 'interval_unit' in payload and payload['interval_unit'] in ('days', 'weeks', 'months'):
            vals['interval_unit'] = payload['interval_unit']
        if 'weekdays' in payload:
            w_raw = payload['weekdays']
            if isinstance(w_raw, list):
                w_clean = [w.lower().strip() for w in w_raw if str(w).lower().strip() in WEEKDAY_MAP]
                vals['weekdays'] = ','.join(w_clean) if w_clean else False

        try:
            if vals:
                plan.write(vals)
            return request.make_json_response(
                self._serialize_plan_for_caller(plan, allowed_ids, include_shipments=True),
                status=200
            )
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/shipments/recurring/<int:recurring_id>/accept', type='http', auth='public', methods=['POST'], csrf=False)
    @jwt_required
    def accept_recurring_shipment(self, recurring_id, **kwargs):
        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        partner_id = int(token_data.get('partner_id'))
        user_id = int(token_data.get('user_id'))

        plan = request.env['sendtrack.recurring.shipment'].sudo().browse(recurring_id)
        if not plan.exists():
            return request.make_json_response({'error': 'Recurring shipment plan not found'}, status=404)

        user = request.env['res.users'].sudo().browse(user_id)
        partner = request.env['res.partner'].sudo().browse(partner_id)
        allowed_ids = self._get_company_partner_ids(partner)
        is_admin = user.has_group('base.group_system')

        if not is_admin and plan.receiver_id.id not in allowed_ids:
            return request.make_json_response({
                'error': 'Solo la empresa receptora puede confirmar este plan recurrente'
            }, status=403)

        if plan.state != 'pending_approval':
            return request.make_json_response({
                'error': f'El plan no está pendiente de confirmación (estado actual: {plan.state})'
            }, status=400)

        try:
            today = fields.Date.context_today(plan)
            initial_run = plan._compute_initial_run_date()
            plan.write({
                'state': 'active',
                'next_run_date': initial_run,
            })

            first_shipment = None
            if initial_run <= today:
                first_shipment = plan.generate_shipment_instance(run_date=today)

            result = self._serialize_plan_for_caller(plan, allowed_ids, include_shipments=True)
            if first_shipment:
                result['first_shipment'] = first_shipment.to_dict()
            return request.make_json_response(result, status=200)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/shipments/recurring/<int:recurring_id>/reject', type='http', auth='public', methods=['POST'], csrf=False)
    @jwt_required
    def reject_recurring_shipment(self, recurring_id, **kwargs):
        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        partner_id = int(token_data.get('partner_id'))
        user_id = int(token_data.get('user_id'))

        plan = request.env['sendtrack.recurring.shipment'].sudo().browse(recurring_id)
        if not plan.exists():
            return request.make_json_response({'error': 'Recurring shipment plan not found'}, status=404)

        user = request.env['res.users'].sudo().browse(user_id)
        partner = request.env['res.partner'].sudo().browse(partner_id)
        allowed_ids = self._get_company_partner_ids(partner)
        is_admin = user.has_group('base.group_system')

        if not is_admin and plan.receiver_id.id not in allowed_ids:
            return request.make_json_response({
                'error': 'Solo la empresa receptora puede rechazar este plan recurrente'
            }, status=403)

        if plan.state != 'pending_approval':
            return request.make_json_response({
                'error': f'El plan no está pendiente de confirmación (estado actual: {plan.state})'
            }, status=400)

        try:
            plan.write({
                'state': 'rejected',
                'next_run_date': False,
            })
            return request.make_json_response(
                self._serialize_plan_for_caller(plan, allowed_ids),
                status=200
            )
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/shipments/recurring/<int:recurring_id>/trigger', type='http', auth='public', methods=['POST'], csrf=False)
    @jwt_required
    def trigger_recurring_shipment_now(self, recurring_id, **kwargs):
        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        partner_id = int(token_data.get('partner_id'))
        user_id = int(token_data.get('user_id'))

        plan = request.env['sendtrack.recurring.shipment'].sudo().browse(recurring_id)
        if not plan.exists():
            return request.make_json_response({'error': 'Recurring shipment plan not found'}, status=404)

        user = request.env['res.users'].sudo().browse(user_id)
        partner = request.env['res.partner'].sudo().browse(partner_id)
        allowed_ids = self._get_company_partner_ids(partner)
        is_admin = user.has_group('base.group_system')

        if not is_admin and plan.partner_id.id not in allowed_ids and (
            not plan.company_partner_id or plan.company_partner_id.id not in allowed_ids
        ):
            return request.make_json_response({'error': 'Forbidden'}, status=403)

        if plan.state in ('pending_approval', 'rejected', 'cancelled', 'completed'):
            return request.make_json_response({'error': f'Cannot trigger a {plan.state} plan'}, status=400)

        try:
            shipment = plan.generate_shipment_instance()
            return request.make_json_response({
                'message': 'Envío recurrente generado manualmente',
                'plan': self._serialize_plan_for_caller(plan, allowed_ids),
                'shipment': shipment.to_dict(),
            }, status=201)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)