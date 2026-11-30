{
    'name': 'SendTrack REST API',
    'version': '19.0.2.0.0',
    'category': 'Services',
    'summary': 'REST API for B2C/B2B authentication, contacts, shipments, recurring deliveries and tickets',
    'depends': ['base', 'contacts', 'sale_management', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/shipment_views.xml',
        'views/recurring_shipment_views.xml',
        'views/ticket_views.xml',
        'views/menu_views.xml',
    ],
    'external_dependencies': {
        'python': ['pyjwt'],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}