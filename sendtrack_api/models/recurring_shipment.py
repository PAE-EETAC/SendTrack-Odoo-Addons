import uuid
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api


WEEKDAY_MAP = {
    'mon': 0,
    'tue': 1,
    'wed': 2,
    'thu': 3,
    'fri': 4,
    'sat': 5,
    'sun': 6,
}


class SendTrackRecurringShipment(models.Model):
    _name = 'sendtrack.recurring.shipment'
    _description = 'Recurring Shipment Plan'
    _order = 'create_date desc'

    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'REC-' + uuid.uuid4().hex[:8].upper()
    )
    partner_id = fields.Many2one('res.partner', string='Created By Contact', required=True, ondelete='restrict')
    company_partner_id = fields.Many2one('res.partner', string='Company Partner', ondelete='restrict')
    sender_id = fields.Many2one('res.partner', string='Sender', required=True, ondelete='restrict')
    receiver_id = fields.Many2one('res.partner', string='Receiver', required=True, ondelete='restrict')
    delivery_address = fields.Text(string='Delivery Address', required=True)
    weight = fields.Float(string='Weight (kg)', default=1.0)
    notes = fields.Text(string='Notes')

    product_id = fields.Many2one('product.product', string='Service Product', required=True, ondelete='restrict')
    price_unit = fields.Float(string='Unit Price', required=True, default=0.0)
    quantity = fields.Float(string='Quantity', default=1.0)
    confirm_sale = fields.Boolean(string='Auto-Confirm Sale Order', default=True)

    recurrence_type = fields.Selection([
        ('interval', 'Cada X días / semanas / meses'),
        ('weekly_days', 'Días específicos de la semana'),
    ], string='Recurrence Type', default='interval', required=True)
    interval_count = fields.Integer(string='Repeat Every', default=1, required=True)
    interval_unit = fields.Selection([
        ('days', 'Días'),
        ('weeks', 'Semanas'),
        ('months', 'Meses'),
    ], string='Interval Unit', default='weeks', required=True)
    weekdays = fields.Char(
        string='Weekdays (comma separated)',
        help='Comma-separated codes: mon,tue,wed,thu,fri,sat,sun'
    )
    time_slot = fields.Selection([
        ('morning', 'Mañana'),
        ('afternoon', 'Tarde'),
    ], string='Franja horaria', default='morning', required=True)

    start_date = fields.Date(string='Start Date', default=fields.Date.context_today, required=True)
    end_date = fields.Date(string='End Date')
    max_occurrences = fields.Integer(string='Max Occurrences (0 = unlimited)', default=0)
    occurrences_created = fields.Integer(string='Shipments Generated', default=0, readonly=True)

    next_run_date = fields.Date(string='Next Run Date')
    last_run_date = fields.Date(string='Last Run Date', readonly=True)

    state = fields.Selection([
        ('pending_approval', 'Pendiente de confirmación'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected'),
    ], string='Status', default='pending_approval', required=True)

    shipment_ids = fields.One2many('sendtrack.shipment', 'recurring_id', string='Generated Shipments')
    shipment_count = fields.Integer(string='Generated Count', compute='_compute_shipment_count')

    @api.depends('shipment_ids')
    def _compute_shipment_count(self):
        for rec in self:
            rec.shipment_count = len(rec.shipment_ids)

    def _get_parsed_weekdays(self):
        self.ensure_one()
        if not self.weekdays:
            return []
        result = []
        for token in self.weekdays.lower().split(','):
            code = token.strip()
            if code in WEEKDAY_MAP and WEEKDAY_MAP[code] not in result:
                result.append(WEEKDAY_MAP[code])
        return sorted(result)

    def _compute_next_date_after(self, base_date):
        self.ensure_one()
        if self.recurrence_type == 'weekly_days':
            target_days = self._get_parsed_weekdays()
            if not target_days:
                return base_date + timedelta(days=7)
            for offset in range(1, 8):
                candidate = base_date + timedelta(days=offset)
                if candidate.weekday() in target_days:
                    return candidate
            return base_date + timedelta(days=7)

        count = max(1, self.interval_count or 1)
        if self.interval_unit == 'days':
            return base_date + timedelta(days=count)
        elif self.interval_unit == 'months':
            return base_date + relativedelta(months=count)
        else:
            return base_date + timedelta(weeks=count)

    def _compute_initial_run_date(self):
        self.ensure_one()
        start = self.start_date or fields.Date.context_today(self)
        if self.recurrence_type == 'weekly_days':
            target_days = self._get_parsed_weekdays()
            if target_days and start.weekday() not in target_days:
                for offset in range(1, 8):
                    candidate = start + timedelta(days=offset)
                    if candidate.weekday() in target_days:
                        return candidate
        return start

    def generate_shipment_instance(self, run_date=None):
        self.ensure_one()
        today = run_date or fields.Date.context_today(self)

        shipment = self.env['sendtrack.shipment'].sudo().create({
            'sender_id': self.sender_id.id,
            'receiver_id': self.receiver_id.id,
            'delivery_address': self.delivery_address,
            'weight': self.weight,
            'time_slot': self.time_slot,
            'notes': self.notes or f'Envío recurrente ({self.name})',
            'status': 'draft',
            'recurring_id': self.id,
        })

        billing_partner = self.company_partner_id or self.partner_id
        order = self.env['sale.order'].sudo().create({
            'partner_id': billing_partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product_id.id,
                'product_uom_qty': self.quantity,
                'price_unit': self.price_unit,
            })],
        })
        if self.confirm_sale:
            order.action_confirm()
        shipment.write({'sale_order_id': order.id})

        new_count = self.occurrences_created + 1
        next_date = self._compute_next_date_after(today)

        vals = {
            'occurrences_created': new_count,
            'last_run_date': today,
            'next_run_date': next_date,
        }
        if (self.max_occurrences and self.max_occurrences > 0 and new_count >= self.max_occurrences) or \
           (self.end_date and next_date > self.end_date):
            vals['state'] = 'completed'
            vals['next_run_date'] = False

        self.write(vals)
        return shipment

    def action_trigger_now(self):
        for rec in self:
            if rec.state in ('active', 'paused'):
                rec.generate_shipment_instance()

    @api.model
    def _cron_process_recurring_shipments(self):
        today = fields.Date.context_today(self)
        due_plans = self.sudo().search([
            ('state', '=', 'active'),
            ('next_run_date', '!=', False),
            ('next_run_date', '<=', today),
        ])
        for plan in due_plans:
            if plan.end_date and plan.next_run_date > plan.end_date:
                plan.write({'state': 'completed', 'next_run_date': False})
                continue
            plan.generate_shipment_instance(run_date=today)

    def to_dict(self, include_shipments=False):
        self.ensure_one()
        data = {
            'id': self.id,
            'name': self.name,
            'partner_id': self.partner_id.id,
            'partner_name': self.partner_id.name,
            'company_partner_id': self.company_partner_id.id if self.company_partner_id else None,
            'company_name': self.company_partner_id.name if self.company_partner_id else '',
            'sender_id': self.sender_id.id,
            'sender_name': self.sender_id.name,
            'sender_email': self.sender_id.email or '',
            'sender_phone': self.sender_id.phone or '',
            'receiver_id': self.receiver_id.id,
            'receiver_name': self.receiver_id.name,
            'receiver_email': self.receiver_id.email or '',
            'receiver_phone': self.receiver_id.phone or '',
            'delivery_address': self.delivery_address,
            'weight': self.weight,
            'notes': self.notes or '',
            'product_id': self.product_id.id,
            'product_name': self.product_id.name,
            'price_unit': self.price_unit,
            'quantity': self.quantity,
            'confirm_sale': self.confirm_sale,
            'recurrence_type': self.recurrence_type,
            'interval_count': self.interval_count,
            'interval_unit': self.interval_unit,
            'weekdays': self._get_parsed_weekdays_codes(),
            'time_slot': self.time_slot or 'morning',
            'start_date': str(self.start_date) if self.start_date else '',
            'end_date': str(self.end_date) if self.end_date else '',
            'max_occurrences': self.max_occurrences,
            'occurrences_created': self.occurrences_created,
            'generated_count': self.occurrences_created,
            'next_run_date': str(self.next_run_date) if self.next_run_date else '',
            'last_run_date': str(self.last_run_date) if self.last_run_date else '',
            'state': self.state,
            'created_at': fields.Datetime.to_string(self.create_date),
        }
        if include_shipments:
            data['shipments'] = [s.to_dict() for s in self.shipment_ids]
        return data

    def _get_parsed_weekdays_codes(self):
        self.ensure_one()
        if not self.weekdays:
            return []
        return [c.strip() for c in self.weekdays.lower().split(',') if c.strip() in WEEKDAY_MAP]