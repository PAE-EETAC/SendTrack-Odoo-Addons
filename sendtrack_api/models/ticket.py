import uuid
from odoo import models, fields, api


class SendTrackTicket(models.Model):
    _name = 'sendtrack.ticket'
    _description = 'Support Ticket'
    _order = 'create_date desc'

    name = fields.Char(
        string='Ticket Number',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'TCK-' + uuid.uuid4().hex[:8].upper()
    )
    title = fields.Char(string='Title', required=True)
    description = fields.Text(string='Description', required=True)
    partner_id = fields.Many2one('res.partner', string='Contact', required=True, ondelete='restrict')
    shipment_id = fields.Many2one('sendtrack.shipment', string='Shipment', ondelete='set null')
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High')
    ], string='Priority', default='medium', required=True)
    status = fields.Selection([
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed')
    ], string='Status', default='open', required=True)

    response = fields.Text(string='Operator Response')
    responded_at = fields.Datetime(string='Responded At', readonly=True)
    responded_by = fields.Many2one('res.users', string='Responded By', readonly=True)

    def write(self, vals):
        if 'response' in vals:
            reply_text = (vals.get('response') or '').strip()
            if reply_text:
                vals['responded_at'] = fields.Datetime.now()
                vals['responded_by'] = self.env.user.id
                if 'status' not in vals:
                    open_tickets = self.filtered(lambda t: t.status == 'open')
                    if open_tickets:
                        open_tickets.write({'status': 'in_progress'})
            else:
                vals['responded_at'] = False
                vals['responded_by'] = False
        return super().write(vals)

    def to_dict(self):
        self.ensure_one()
        return {
            'id': self.id,
            'name': self.name,
            'title': self.title,
            'description': self.description,
            'partner_id': self.partner_id.id,
            'partner_name': self.partner_id.name,
            'partner_email': self.partner_id.email or '',
            'shipment_id': self.shipment_id.id if self.shipment_id else None,
            'shipment_tracking_code': self.shipment_id.tracking_code if self.shipment_id else '',
            'priority': self.priority,
            'status': self.status,
            'response': self.response or '',
            'responded_at': fields.Datetime.to_string(self.responded_at) if self.responded_at else '',
            'responded_by': self.responded_by.name if self.responded_by else '',
            'created_at': fields.Datetime.to_string(self.create_date)
        }