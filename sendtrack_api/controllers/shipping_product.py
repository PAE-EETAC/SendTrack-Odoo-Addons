from odoo.http import request


SHIPPING_PRODUCT_CODE = 'SENDTRACK_SHIPPING'
SHIPPING_PRODUCT_NAME = 'Servicio de envío SendTrack'


def get_shipping_product(product_id=None, price_unit=0.0):
    """Return a valid product for a shipment, provisioning the shared one if needed.

    Older clients send product_id=1. That identifier is not stable between Odoo
    databases, so an absent or stale identifier falls back to our stable internal
    code instead of making every customer configure Odoo manually.
    """
    product_model = request.env['product.product'].sudo()

    if product_id:
        try:
            product = product_model.browse(int(product_id))
            if product.exists():
                return product
        except (TypeError, ValueError):
            pass

    product = product_model.search([('default_code', '=', SHIPPING_PRODUCT_CODE)], limit=1)
    if product:
        return product

    template = request.env['product.template'].sudo().create({
        'name': SHIPPING_PRODUCT_NAME,
        'default_code': SHIPPING_PRODUCT_CODE,
        'type': 'service',
        'sale_ok': True,
        'purchase_ok': False,
        'list_price': float(price_unit or 0.0),
    })
    return template.product_variant_id
