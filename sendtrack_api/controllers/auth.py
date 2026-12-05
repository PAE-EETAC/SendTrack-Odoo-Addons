import json
from odoo import http
from odoo.http import request
from odoo.exceptions import AccessDenied
from .jwt_auth import generate_token, jwt_required, validate_token


class AuthApiController(http.Controller):

    def _get_or_create_b2b_tag(self):
        tag_model = request.env['res.partner.category'].sudo()
        tag = tag_model.search([('name', '=', 'Cliente B2B')], limit=1)
        if not tag:
            tag = tag_model.create({'name': 'Cliente B2B'})
        return tag

    def _build_b2b_user_payload(self, user, partner, token=None):
        company_partner = partner.parent_id if (partner.parent_id and partner.parent_id.is_company) else (
            partner if partner.is_company else None
        )
        data = {
            'user_id': user.id,
            'partner_id': partner.id,
            'name': user.name,
            'email': user.email or '',
            'phone': partner.phone or '',
            'street': partner.street or '',
            'job_position': partner.function or '',
            'is_business': bool(company_partner),
            'company_partner_id': company_partner.id if company_partner else None,
            'company_name': company_partner.name if company_partner else '',
            'company_vat': (company_partner.vat or '') if company_partner else '',
            'company_street': (company_partner.street or '') if company_partner else '',
            'company_phone': (company_partner.phone or '') if company_partner else '',
        }
        if token:
            data['token'] = token
        return data

    # -------------------------------------------------------------------------
    # ENDPOINTS B2C ESTÁNDAR (RETROCOMPATIBLES)
    # -------------------------------------------------------------------------

    @http.route('/api/auth/login', type='http', auth='public', methods=['POST'], csrf=False)
    def login(self, **kwargs):
        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        login = payload.get('login') or payload.get('email')
        password = payload.get('password')

        if not login or not password:
            return request.make_json_response({'error': 'Fields email and password are required'}, status=400)

        try:
            credential = {'login': login, 'password': password, 'type': 'password'}
            auth_info = request.session.authenticate(request.env, credential)
            uid = auth_info.get('uid') or request.session.uid
            if not uid:
                return request.make_json_response({'error': 'Invalid credentials'}, status=401)

            user = request.env['res.users'].sudo().browse(uid)
            partner = user.partner_id

            token = generate_token(user.id, partner.id)

            response_data = {
                'token': token,
                'user_id': user.id,
                'partner_id': partner.id,
                'name': user.name,
                'email': user.email or '',
                'phone': partner.phone or '',
                'street': partner.street or ''
            }
            return request.make_json_response(response_data, status=200)
        except AccessDenied:
            return request.make_json_response({'error': 'Invalid credentials'}, status=401)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/auth/logout', type='http', auth='public', methods=['POST'], csrf=False)
    def logout(self, **kwargs):
        return request.make_json_response({'status': 'logged_out'}, status=200)

    @http.route('/api/auth/me', type='http', auth='public', methods=['PUT'], csrf=False)
    @jwt_required
    def update_profile(self, **kwargs):
        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        user_id = int(token_data.get('user_id'))

        user = request.env['res.users'].sudo().browse(user_id)
        if not user.exists():
            return request.make_json_response({'error': 'User not found'}, status=404)

        partner = user.partner_id
        vals_user = {}
        vals_partner = {}

        if 'name' in payload and payload['name']:
            vals_user['name'] = payload['name']
            vals_partner['name'] = payload['name']
        if 'phone' in payload:
            vals_partner['phone'] = payload['phone']
        if 'street' in payload:
            vals_partner['street'] = payload['street']

        try:
            if vals_user:
                user.write(vals_user)
            if vals_partner:
                partner.write(vals_partner)

            return request.make_json_response({
                'user_id': user.id,
                'partner_id': partner.id,
                'name': user.name,
                'email': user.email or '',
                'phone': partner.phone or '',
                'street': partner.street or ''
            }, status=200)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/auth/register', type='http', auth='public', methods=['POST'], csrf=False)
    def register(self, **kwargs):
        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        name = payload.get('name')
        email = payload.get('email')
        password = payload.get('password')
        phone = payload.get('phone', '')
        street = payload.get('street', '')

        if not name or not email or not password:
            return request.make_json_response({'error': 'Fields name, email and password are required'}, status=400)

        existing_user = request.env['res.users'].sudo().search([('login', '=', email)], limit=1)
        if existing_user:
            return request.make_json_response({'error': 'User with this email already exists'}, status=409)

        try:
            company = request.env['res.company'].sudo().search([], order='id asc', limit=1)
            company_id = company.id if company else 1

            user = request.env['res.users'].sudo().with_company(company_id).create({
                'name': name,
                'login': email,
                'email': email,
                'password': password,
                'company_id': company_id,
                'company_ids': [(6, 0, [company_id])],
            })

            partner = user.partner_id
            partner.sudo().write({
                'phone': phone,
                'street': street,
                'company_id': company_id,
            })

            response_data = {
                'user_id': user.id,
                'partner_id': partner.id,
                'name': user.name,
                'email': user.email,
                'phone': phone,
                'street': street
            }
            return request.make_json_response(response_data, status=201)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    # -------------------------------------------------------------------------
    # ENDPOINTS B2B (EMPRESAS Y EMPLEADOS VINCULADOS)
    # -------------------------------------------------------------------------

    @http.route('/api/auth/business/register', type='http', auth='public', methods=['POST'], csrf=False)
    def register_business(self, **kwargs):
        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        name = (payload.get('name') or '').strip()
        email = (payload.get('email') or '').strip()
        password = payload.get('password') or ''
        phone = (payload.get('phone') or '').strip()
        street = (payload.get('street') or '').strip()
        job_position = (payload.get('job_position') or '').strip()

        company_name = (payload.get('company_name') or '').strip()
        company_vat = (payload.get('company_vat') or payload.get('vat') or '').strip()
        company_street = (payload.get('company_street') or street).strip()
        company_phone = (payload.get('company_phone') or phone).strip()

        if not name or not email or not password or not company_name:
            return request.make_json_response({
                'error': 'Los campos name, email, password y company_name son obligatorios'
            }, status=400)

        existing_user = request.env['res.users'].sudo().search([('login', '=', email)], limit=1)
        if existing_user:
            return request.make_json_response({'error': 'Ya existe un usuario registrado con este email'}, status=409)

        try:
            odoo_company = request.env['res.company'].sudo().search([], order='id asc', limit=1)
            odoo_company_id = odoo_company.id if odoo_company else 1
            b2b_tag = self._get_or_create_b2b_tag()
            partner_model = request.env['res.partner'].sudo()

            # Buscar empresa existente por CIF/VAT o por email corporativo (si recibió un plan previo)
            company_partner = False
            if company_vat:
                company_partner = partner_model.search([
                    ('is_company', '=', True),
                    ('vat', '=ilike', company_vat)
                ], limit=1)
            if not company_partner and email:
                company_partner = partner_model.search([
                    ('is_company', '=', True),
                    ('email', '=ilike', email)
                ], limit=1)

            if not company_partner:
                company_partner = partner_model.create({
                    'name': company_name,
                    'is_company': True,
                    'company_type': 'company',
                    'vat': company_vat or False,
                    'street': company_street,
                    'phone': company_phone,
                    'email': email,
                    'company_id': odoo_company_id,
                    'category_id': [(4, b2b_tag.id)],
                })
            else:
                update_vals = {
                    'category_id': [(4, b2b_tag.id)],
                }
                if company_name and not company_partner.name:
                    update_vals['name'] = company_name
                if company_vat and not company_partner.vat:
                    update_vals['vat'] = company_vat
                if company_street and not company_partner.street:
                    update_vals['street'] = company_street
                if company_phone and not company_partner.phone:
                    update_vals['phone'] = company_phone
                if email and not company_partner.email:
                    update_vals['email'] = email
                if not company_partner.company_id:
                    update_vals['company_id'] = odoo_company_id
                company_partner.write(update_vals)

            # Crear usuario en Odoo y vincular su contacto como empleado de la empresa
            user = request.env['res.users'].sudo().with_company(odoo_company_id).create({
                'name': name,
                'login': email,
                'email': email,
                'password': password,
                'company_id': odoo_company_id,
                'company_ids': [(6, 0, [odoo_company_id])],
            })

            partner = user.partner_id
            partner.sudo().write({
                'parent_id': company_partner.id,
                'type': 'contact',
                'function': job_position,
                'phone': phone,
                'street': street or company_street,
                'company_id': odoo_company_id,
                'category_id': [(4, b2b_tag.id)],
            })

            token = generate_token(user.id, partner.id)
            response_data = self._build_b2b_user_payload(user, partner, token=token)
            return request.make_json_response(response_data, status=201)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/auth/business/login', type='http', auth='public', methods=['POST'], csrf=False)
    def login_business(self, **kwargs):
        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        login = payload.get('login') or payload.get('email')
        password = payload.get('password')

        if not login or not password:
            return request.make_json_response({'error': 'Los campos email y password son obligatorios'}, status=400)

        try:
            credential = {'login': login, 'password': password, 'type': 'password'}
            auth_info = request.session.authenticate(request.env, credential)
            uid = auth_info.get('uid') or request.session.uid
            if not uid:
                return request.make_json_response({'error': 'Credenciales inválidas'}, status=401)

            user = request.env['res.users'].sudo().browse(uid)
            partner = user.partner_id

            is_b2b = bool((partner.parent_id and partner.parent_id.is_company) or partner.is_company)
            if not is_b2b:
                return request.make_json_response({
                    'error': 'Esta cuenta corresponde a un cliente particular (B2C). Accede desde la app SendTrack estándar o registra una empresa.'
                }, status=403)

            token = generate_token(user.id, partner.id)
            response_data = self._build_b2b_user_payload(user, partner, token=token)
            return request.make_json_response(response_data, status=200)
        except AccessDenied:
            return request.make_json_response({'error': 'Credenciales inválidas'}, status=401)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)

    @http.route('/api/auth/business/me', type='http', auth='public', methods=['GET', 'PUT'], csrf=False)
    @jwt_required
    def business_profile(self, **kwargs):
        token = request.httprequest.headers.get('Authorization').split(' ', 1)[1]
        token_data = validate_token(token)
        user_id = int(token_data.get('user_id'))

        user = request.env['res.users'].sudo().browse(user_id)
        if not user.exists():
            return request.make_json_response({'error': 'User not found'}, status=404)

        partner = user.partner_id
        company_partner = partner.parent_id if (partner.parent_id and partner.parent_id.is_company) else (
            partner if partner.is_company else None
        )

        if request.httprequest.method == 'GET':
            return request.make_json_response(self._build_b2b_user_payload(user, partner), status=200)

        try:
            payload = json.loads(request.httprequest.data.decode('utf-8'))
        except Exception:
            payload = kwargs

        vals_user = {}
        vals_partner = {}
        vals_company = {}

        if payload.get('name'):
            vals_user['name'] = payload['name']
            vals_partner['name'] = payload['name']
        if 'phone' in payload:
            vals_partner['phone'] = payload['phone']
        if 'street' in payload:
            vals_partner['street'] = payload['street']
        if 'job_position' in payload:
            vals_partner['function'] = payload['job_position']

        if company_partner:
            if payload.get('company_name'):
                vals_company['name'] = payload['company_name']
            if 'company_vat' in payload:
                vals_company['vat'] = payload['company_vat'] or False
            if 'company_street' in payload:
                vals_company['street'] = payload['company_street']
            if 'company_phone' in payload:
                vals_company['phone'] = payload['company_phone']

        try:
            if vals_user:
                user.write(vals_user)
            if vals_partner:
                partner.write(vals_partner)
            if vals_company and company_partner:
                company_partner.write(vals_company)

            return request.make_json_response(self._build_b2b_user_payload(user, partner), status=200)
        except Exception as e:
            return request.make_json_response({'error': str(e)}, status=500)