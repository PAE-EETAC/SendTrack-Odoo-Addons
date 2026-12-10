import base64
import uuid
from odoo import models, fields, api


class SendTrackShipment(models.Model):
    _name = 'sendtrack.shipment'
    _description = 'Shipment'
    _order = 'create_date desc'

    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'SHP-' + uuid.uuid4().hex[:8].upper()
    )
    tracking_code = fields.Char(
        string='Tracking Code',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: uuid.uuid4().hex[:12].upper()
    )
    qr_code = fields.Binary(
        string='Código QR',
        attachment=True,
        readonly=True,
        copy=False,
    )
    sender_id = fields.Many2one('res.partner', string='Sender', required=True, ondelete='restrict')
    receiver_id = fields.Many2one('res.partner', string='Receiver', required=True, ondelete='restrict')
    delivery_address = fields.Text(string='Delivery Address', required=True)
    weight = fields.Float(string='Weight (kg)', default=1.0)
    time_slot = fields.Selection([
        ('morning', 'Mañana'),
        ('afternoon', 'Tarde'),
    ], string='Franja horaria')
    status = fields.Selection([
        ('draft', 'Draft'),
        ('in_transit', 'In Transit'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', required=True)
    notes = fields.Text(string='Notes')
    sale_order_id = fields.Many2one('sale.order', string='Sale Order', readonly=True, ondelete='set null')
    recurring_id = fields.Many2one('sendtrack.recurring.shipment', string='Recurring Plan', readonly=True, ondelete='set null')

    def _build_qr_base64(self):
        self.ensure_one()
        qr_payload = f'SENDTRACK|{self.name}|{self.tracking_code}'
        try:
            png_bytes = self.env['ir.actions.report'].sudo().barcode(
                'QR', qr_payload, width=220, height=220
            )
            if png_bytes:
                return base64.b64encode(png_bytes).decode('utf-8')
        except Exception:
            pass
        return False

    def _ensure_qr_code(self):
        for rec in self:
            if not rec.qr_code:
                qr_b64 = rec._build_qr_base64()
                if qr_b64:
                    rec.sudo().write({'qr_code': qr_b64})

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._ensure_qr_code()
        return records

    def to_dict(self):
        self.ensure_one()
        if not self.qr_code:
            self._ensure_qr_code()

        qr_b64 = ''
        if self.qr_code:
            qr_b64 = self.qr_code.decode('utf-8') if isinstance(self.qr_code, bytes) else str(self.qr_code)

        return {
            'id': self.id,
            'name': self.name,
            'tracking_code': self.tracking_code,
            'qr_code': qr_b64,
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
            'time_slot': self.time_slot or '',
            'status': self.status,
            'notes': self.notes or '',
            'sale_order_id': self.sale_order_id.id if self.sale_order_id else None,
            'sale_order_name': self.sale_order_id.name if self.sale_order_id else '',
            'recurring_id': self.recurring_id.id if self.recurring_id else None,
            'recurring_name': self.recurring_id.name if self.recurring_id else '',
            'created_at': fields.Datetime.to_string(self.create_date)
        }