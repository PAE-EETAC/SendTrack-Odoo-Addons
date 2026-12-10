from odoo import http
from odoo.http import request


class DocsApiController(http.Controller):

    @http.route('/api/openapi.json', type='http', auth='public', methods=['GET'], csrf=False)
    def openapi_json(self):
        spec = {
            "openapi": "3.0.0",
            "info": {
                "title": "SendTrack Odoo REST API",
                "version": "1.2.0",
                "description": "API REST para gestion de autenticacion, contactos, envios con QR identificativo, ventas, facturacion y tickets con respuesta de operario en Odoo"
            },
            "servers": [
                {"url": "/", "description": "Server"}
            ],
            "tags": [
                {"name": "Autenticación", "description": "Registro, inicio de sesión y gestión de perfil de usuario"},
                {"name": "Autenticación B2B", "description": "Registro, inicio de sesión y perfil de empresas y empleados vinculados"},
                {"name": "Envíos", "description": "Gestión de paquetes, código QR identificativo, seguimiento y actualización de envíos"},
                {"name": "Envíos recurrentes B2B", "description": "Creación, confirmación y gestión de planes de envíos recurrentes entre empresas"},
                {"name": "Presupuestos y Ventas", "description": "Consulta y confirmación de presupuestos comerciales asociados a envíos"},
                {"name": "Facturas", "description": "Generación, validación y consulta de facturas de clientes"},
                {"name": "Tickets de Soporte", "description": "Gestión de incidencias, soporte técnico y respuestas de operarios"}
            ],
            "paths": {
                "/api/auth/business/register": {
                    "post": {
                        "tags": ["Autenticación B2B"],
                        "summary": "Registrar empresa y empleado B2B",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["name", "email", "password", "company_name"],
                                        "properties": {
                                            "name": {"type": "string", "example": "Ana García"},
                                            "email": {"type": "string", "format": "email", "example": "ana@empresa.com"},
                                            "password": {"type": "string", "format": "password", "example": "mypassword123"},
                                            "phone": {"type": "string", "example": "600112233"},
                                            "street": {"type": "string", "example": "Calle Mayor 10"},
                                            "job_position": {"type": "string", "example": "Responsable de logística"},
                                            "company_name": {"type": "string", "example": "Empresa Demo S.L."},
                                            "company_vat": {"type": "string", "example": "B12345678"},
                                            "company_street": {"type": "string", "example": "Avenida Diagonal 200"},
                                            "company_phone": {"type": "string", "example": "931234567"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "201": {"description": "Empresa y empleado creados; devuelve un JWT"},
                            "400": {"description": "Faltan campos obligatorios"},
                            "409": {"description": "Ya existe un usuario con ese email"}
                        }
                    }
                },
                "/api/auth/business/login": {
                    "post": {
                        "tags": ["Autenticación B2B"],
                        "summary": "Iniciar sesión como usuario B2B",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["email", "password"],
                                        "properties": {
                                            "email": {"type": "string", "format": "email", "example": "ana@empresa.com"},
                                            "password": {"type": "string", "format": "password", "example": "mypassword123"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Login B2B correcto; devuelve un JWT"},
                            "401": {"description": "Credenciales inválidas"},
                            "403": {"description": "La cuenta no pertenece a una empresa"}
                        }
                    }
                },
                "/api/auth/business/me": {
                    "get": {
                        "tags": ["Autenticación B2B"],
                        "summary": "Obtener el perfil B2B autenticado",
                        "security": [{"BearerAuth": []}],
                        "responses": {
                            "200": {"description": "Perfil del empleado y de su empresa"},
                            "401": {"description": "Token ausente o inválido"},
                            "404": {"description": "Usuario no encontrado"}
                        }
                    },
                    "put": {
                        "tags": ["Autenticación B2B"],
                        "summary": "Actualizar el perfil B2B autenticado",
                        "security": [{"BearerAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string", "example": "Ana García"},
                                            "phone": {"type": "string", "example": "600998877"},
                                            "street": {"type": "string", "example": "Calle Nueva 5"},
                                            "job_position": {"type": "string", "example": "Directora de operaciones"},
                                            "company_name": {"type": "string", "example": "Empresa Demo S.L."},
                                            "company_vat": {"type": "string", "example": "B12345678"},
                                            "company_street": {"type": "string", "example": "Avenida Diagonal 200"},
                                            "company_phone": {"type": "string", "example": "931234567"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Perfil actualizado"},
                            "401": {"description": "Token ausente o inválido"},
                            "404": {"description": "Usuario no encontrado"}
                        }
                    }
                },
                "/api/auth/register": {
                    "post": {
                        "tags": ["Autenticación"],
                        "summary": "Registrar nuevo usuario y contacto",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["name", "email", "password"],
                                        "properties": {
                                            "name": {"type": "string", "example": "Carlos Gomez"},
                                            "email": {"type": "string", "example": "carlos@test.com"},
                                            "password": {"type": "string", "example": "mypassword123"},
                                            "phone": {"type": "string", "example": "600112233"},
                                            "street": {"type": "string", "example": "Calle Mayor 10"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "201": {"description": "Usuario y contacto creados"},
                            "400": {"description": "Parametros requeridos faltantes"},
                            "409": {"description": "Email ya existente"}
                        }
                    }
                },
                "/api/auth/login": {
                    "post": {
                        "tags": ["Autenticación"],
                        "summary": "Iniciar sesion",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["email", "password"],
                                        "properties": {
                                            "email": {"type": "string", "example": "carlos@test.com"},
                                            "password": {"type": "string", "example": "mypassword123"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Login exitoso, devuelve token JWT"},
                            "401": {"description": "Credenciales invalidas"}
                        }
                    }
                },
                "/api/auth/logout": {
                    "post": {
                        "tags": ["Autenticación"],
                        "summary": "Cerrar sesion",
                        "responses": {
                            "200": {"description": "Sesion cerrada"}
                        }
                    }
                },
                "/api/auth/me": {
                    "put": {
                        "tags": ["Autenticación"],
                        "summary": "Actualizar perfil del usuario autenticado",
                        "security": [{"BearerAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string", "example": "Carlos Gomez"},
                                            "phone": {"type": "string", "example": "611223344"},
                                            "street": {"type": "string", "example": "Avinguda Diagonal 100"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Perfil actualizado exitosamente"},
                            "401": {"description": "No autorizado"}
                        }
                    }
                },
                "/api/shipments": {
                    "post": {
                        "tags": ["Envíos"],
                        "summary": "Crear envio para el usuario autenticado",
                        "security": [{"BearerAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["product_id", "price_unit"],
                                        "properties": {
                                            "product_id": {"type": "integer", "example": 1},
                                            "price_unit": {"type": "number", "example": 25.50},
                                            "quantity": {"type": "number", "example": 1.0},
                                            "delivery_address": {"type": "string", "example": "Avenida Diagonal 200, Barcelona"},
                                            "sender_id": {"type": "integer", "example": 68},
                                            "weight": {"type": "number", "example": 2.5},
                                            "time_slot": {"type": "string", "enum": ["morning", "afternoon"], "example": "morning"},
                                            "notes": {"type": "string", "example": "Timbre 2B"},
                                            "confirm_sale": {"type": "boolean", "example": True, "description": "Confirmar la venta inmediatamente (true) o dejar en presupuesto borrador (false)"}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "201": {"description": "Envio creado exitosamente con su codigo QR identificativo (qr_code en PNG Base64)"},
                            "400": {"description": "Datos obligatorios faltantes"}
                        }
                    }
                },
                "/api/shipments/{shipment_id}": {
                    "put": {
                        "tags": ["Envíos"],
                        "summary": "Actualizar envio en borrador",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "delivery_address": {"type": "string", "example": "Carrer Nou 45, Barcelona"},
                                            "notes": {"type": "string", "example": "Dejar con el conserje"},
                                            "weight": {"type": "number", "example": 3.0},
                                            "time_slot": {"type": "string", "enum": ["morning", "afternoon"]}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Envio actualizado exitosamente"},
                            "400": {"description": "El envio solo se puede modificar en estado borrador"},
                            "403": {"description": "No autorizado para modificar este envio"},
                            "404": {"description": "Envio no encontrado"}
                        }
                    }
                },
                "/api/shipments/me": {
                    "get": {
                        "tags": ["Envíos"],
                        "summary": "Listar mis envios (usuario autenticado)",
                        "security": [{"BearerAuth": []}],
                        "responses": {
                            "200": {"description": "Listado de envios del usuario incluyendo qr_code (PNG Base64) en cada envio"}
                        }
                    }
                },
                "/api/shipments/person/{partner_id}": {
                    "get": {
                        "tags": ["Envíos"],
                        "summary": "Listar envios de una persona",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "partner_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            },
                            {
                                "name": "role",
                                "in": "query",
                                "required": False,
                                "schema": {
                                    "type": "string",
                                    "enum": ["all", "sender", "receiver"],
                                    "default": "all"
                                }
                            }
                        ],
                        "responses": {
                            "200": {"description": "Listado de envios incluyendo qr_code (PNG Base64)"},
                            "404": {"description": "Contacto no encontrado"}
                        }
                    }
                },
                "/api/shipments/track/{tracking_code}": {
                    "get": {
                        "tags": ["Envíos"],
                        "summary": "Rastrear envio por tracking code",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "tracking_code",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Detalles del envio incluyendo qr_code (PNG Base64)"},
                            "404": {"description": "Envio no encontrado"}
                        }
                    }
                },
                "/api/shipments/{shipment_id}/sale": {
                    "get": {
                        "tags": ["Presupuestos y Ventas"],
                        "summary": "Consultar presupuesto o venta asociada a un envio",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Detalles del presupuesto o venta"},
                            "403": {"description": "No autorizado para ver este presupuesto"},
                            "404": {"description": "Envio o presupuesto no encontrado"}
                        }
                    }
                },
                "/api/shipments/{shipment_id}/sale/confirm": {
                    "post": {
                        "tags": ["Presupuestos y Ventas"],
                        "summary": "Confirmar presupuesto asociado a un envio",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Presupuesto confirmado exitosamente"},
                            "400": {"description": "Estado invalido para confirmacion"},
                            "403": {"description": "No autorizado para confirmar este presupuesto"},
                            "404": {"description": "Envio o presupuesto no encontrado"}
                        }
                    }
                },
                "/api/shipments/{shipment_id}/invoice": {
                    "get": {
                        "tags": ["Facturas"],
                        "summary": "Consultar factura asociada a un envio",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Detalles de la factura"},
                            "403": {"description": "No autorizado"},
                            "404": {"description": "Envio o factura no encontrada"}
                        }
                    },
                    "post": {
                        "tags": ["Facturas"],
                        "summary": "Generar factura borrador desde un envio",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "201": {"description": "Factura borrador creada exitosamente"},
                            "400": {"description": "El pedido debe estar confirmado primero"},
                            "409": {"description": "Ya existe una factura para este envio"}
                        }
                    }
                },
                "/api/shipments/{shipment_id}/invoice/post": {
                    "post": {
                        "tags": ["Facturas"],
                        "summary": "Publicar factura de un envio",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Factura validada y publicada con numero oficial"},
                            "404": {"description": "Factura borrador no encontrada"}
                        }
                    }
                },
                "/api/shipments/{shipment_id}/invoice/pdf": {
                    "get": {
                        "tags": ["Facturas"],
                        "summary": "Descargar factura oficial en PDF asociada a un envio",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "shipment_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Archivo PDF de la factura (application/pdf)"},
                            "403": {"description": "No autorizado"},
                            "404": {"description": "Envio o factura no encontrada"},
                            "500": {"description": "Error al renderizar el reporte PDF"}
                        }
                    }
                },
                "/api/invoices/{invoice_id}/post": {
                    "post": {
                        "tags": ["Facturas"],
                        "summary": "Publicar factura por ID",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "invoice_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Factura validada y publicada"},
                            "403": {"description": "No autorizado"},
                            "404": {"description": "Factura no encontrada"}
                        }
                    }
                },
                "/api/invoices/{invoice_id}/pdf": {
                    "get": {
                        "tags": ["Facturas"],
                        "summary": "Descargar archivo PDF oficial de una factura",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "invoice_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Archivo PDF de la factura (application/pdf)"},
                            "403": {"description": "No autorizado"},
                            "404": {"description": "Factura no encontrada"},
                            "500": {"description": "Error al renderizar el reporte PDF"}
                        }
                    }
                },
                "/api/invoices/me": {
                    "get": {
                        "tags": ["Facturas"],
                        "summary": "Listar facturas del usuario autenticado",
                        "security": [{"BearerAuth": []}],
                        "responses": {
                            "200": {"description": "Listado de facturas"},
                            "401": {"description": "No autenticado"}
                        }
                    }
                },
                "/api/invoices/person/{partner_id}": {
                    "get": {
                        "tags": ["Facturas"],
                        "summary": "Listar facturas de un contacto",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "partner_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Listado de facturas"},
                            "403": {"description": "No autorizado"},
                            "404": {"description": "Contacto no encontrado"}
                        }
                    }
                },
                "/api/tickets": {
                    "post": {
                        "tags": ["Tickets de Soporte"],
                        "summary": "Crear ticket de soporte",
                        "security": [{"BearerAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["title", "description", "partner_id"],
                                        "properties": {
                                            "title": {"type": "string", "example": "Paquete retrasado"},
                                            "description": {"type": "string", "example": "No ha llegado en la fecha prevista"},
                                            "partner_id": {"type": "integer", "example": 3},
                                            "shipment_id": {"type": "integer", "example": 12},
                                            "tracking_code": {"type": "string", "example": "8A7B6C5D4E3F"},
                                            "priority": {
                                                "type": "string",
                                                "enum": ["low", "medium", "high"],
                                                "default": "medium"
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "201": {"description": "Ticket creado"},
                            "400": {"description": "Campos obligatorios faltantes"}
                        }
                    }
                },
                "/api/tickets/me": {
                    "get": {
                        "tags": ["Tickets de Soporte"],
                        "summary": "Listar mis tickets de soporte (usuario o empresa autenticada)",
                        "description": "Devuelve los tickets creados por el usuario autenticado (o por toda su empresa en cuentas B2B), incluyendo la respuesta del operario (response, responded_at, responded_by).",
                        "security": [{"BearerAuth": []}],
                        "responses": {
                            "200": {"description": "Listado de tickets con respuesta del operario"},
                            "401": {"description": "Token ausente o inválido"},
                            "404": {"description": "Contacto no encontrado"}
                        }
                    }
                },
                "/api/tickets/{ticket_id}": {
                    "put": {
                        "tags": ["Tickets de Soporte"],
                        "summary": "Actualizar ticket de soporte o registrar respuesta",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "ticket_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "title": {"type": "string", "example": "Paquete danado - reclamacion"},
                                            "description": {"type": "string", "example": "Se adjunta fotografia de la rotura"},
                                            "response": {"type": "string", "example": "Hemos gestionado la incidencia y reprogramado la entrega para mañana."},
                                            "priority": {
                                                "type": "string",
                                                "enum": ["low", "medium", "high"]
                                            },
                                            "status": {
                                                "type": "string",
                                                "enum": ["open", "in_progress", "resolved", "closed"]
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Ticket actualizado exitosamente (si se incluye response, guarda responded_at/responded_by y pasa de open a in_progress)"},
                            "400": {"description": "Datos o estado invalidos"},
                            "403": {"description": "No autorizado"},
                            "404": {"description": "Ticket no encontrado"}
                        }
                    }
                },
                "/api/tickets/person/{partner_id}": {
                    "get": {
                        "tags": ["Tickets de Soporte"],
                        "summary": "Listar tickets de una persona o empresa",
                        "security": [{"BearerAuth": []}],
                        "parameters": [
                            {
                                "name": "partner_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "integer"}
                            }
                        ],
                        "responses": {
                            "200": {"description": "Listado de tickets con respuesta del operario (response, responded_at, responded_by)"},
                            "404": {"description": "Contacto no encontrado"}
                        }
                    }
                },
                "/api/shipments/recurring": {
                    "post": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Crear una solicitud de plan de envío recurrente",
                        "description": "Crea el plan en estado pending_approval sin activar ni generar envíos en Odoo hasta que la empresa receptora lo confirme.",
                        "security": [{"BearerAuth": []}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "required": ["product_id", "price_unit"],
                                        "properties": {
                                            "product_id": {"type": "integer", "example": 1},
                                            "price_unit": {"type": "number", "format": "float", "example": 25.5},
                                            "quantity": {"type": "number", "format": "float", "default": 1.0, "example": 2.0},
                                            "weight": {"type": "number", "format": "float", "default": 1.0, "example": 2.5},
                                            "delivery_address": {"type": "string", "example": "Avenida Diagonal 200, Barcelona"},
                                            "notes": {"type": "string", "example": "Entrega semanal"},
                                            "confirm_sale": {"type": "boolean", "default": True, "example": True},
                                            "sender_id": {"type": "integer", "example": 1},
                                            "receiver_id": {"type": "integer", "example": 9},
                                            "receiver_name": {"type": "string", "example": "Empresa Receptora S.L."},
                                            "receiver_email": {"type": "string", "format": "email", "example": "logistica@receptora.com"},
                                            "receiver_phone": {"type": "string", "example": "600123456"},
                                            "recurrence_type": {"type": "string", "enum": ["interval", "weekly_days"], "default": "interval"},
                                            "interval_count": {"type": "integer", "minimum": 1, "default": 1, "example": 1},
                                            "interval_unit": {"type": "string", "enum": ["days", "weeks", "months"], "default": "weeks"},
                                            "weekdays": {"type": "array", "items": {"type": "string", "enum": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]}, "example": ["mon", "wed"]},
                                            "time_slot": {"type": "string", "enum": ["morning", "afternoon"], "default": "morning", "example": "morning", "description": "Franja horaria de recogida/entrega (morning = Mañana, afternoon = Tarde)"},
                                            "start_date": {"type": "string", "format": "date", "example": "2026-12-01"},
                                            "end_date": {"type": "string", "format": "date", "example": "2027-06-01"},
                                            "max_occurrences": {"type": "integer", "minimum": 0, "default": 0, "example": 10}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "201": {"description": "Solicitud de plan recurrente creada en estado pending_approval"},
                            "400": {"description": "Datos inválidos"},
                            "401": {"description": "Token ausente o inválido"},
                            "404": {"description": "Cliente o producto no encontrado"}
                        }
                    }
                },
                "/api/shipments/recurring/me": {
                    "get": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Listar los planes recurrentes enviados y recibidos por la empresa",
                        "description": "Devuelve todos los planes vinculados a la empresa (tanto como remitente role=sender como receptora role=receiver), incluyendo franja horaria (time_slot) y estado (pending_approval, active, paused, completed, cancelled, rejected).",
                        "security": [{"BearerAuth": []}],
                        "responses": {
                            "200": {"description": "Listado de planes recurrentes"},
                            "401": {"description": "Token ausente o inválido"}
                        }
                    }
                },
                "/api/shipments/recurring/{recurring_id}": {
                    "get": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Obtener un plan recurrente",
                        "security": [{"BearerAuth": []}],
                        "parameters": [{"name": "recurring_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                        "responses": {
                            "200": {"description": "Detalle del plan (con time_slot, state y role) y sus envíos generados"},
                            "401": {"description": "Token ausente o inválido"},
                            "403": {"description": "El plan no pertenece a la empresa del usuario"},
                            "404": {"description": "Plan no encontrado"}
                        }
                    },
                    "put": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Actualizar un plan recurrente",
                        "security": [{"BearerAuth": []}],
                        "parameters": [{"name": "recurring_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "state": {"type": "string", "enum": ["active", "paused", "cancelled"]},
                                            "delivery_address": {"type": "string", "example": "Calle Nueva 5"},
                                            "notes": {"type": "string"},
                                            "weight": {"type": "number", "format": "float"},
                                            "time_slot": {"type": "string", "enum": ["morning", "afternoon"]},
                                            "interval_count": {"type": "integer", "minimum": 1},
                                            "interval_unit": {"type": "string", "enum": ["days", "weeks", "months"]},
                                            "weekdays": {"type": "array", "items": {"type": "string", "enum": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]}}
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {"description": "Plan actualizado"},
                            "400": {"description": "Datos inválidos o el plan aún requiere confirmación de la empresa receptora"},
                            "401": {"description": "Token ausente o inválido"},
                            "403": {"description": "El plan no pertenece a la empresa del usuario"},
                            "404": {"description": "Plan no encontrado"}
                        }
                    },
                    "delete": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Cancelar un plan recurrente",
                        "security": [{"BearerAuth": []}],
                        "parameters": [{"name": "recurring_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                        "responses": {
                            "200": {"description": "Plan cancelado"},
                            "401": {"description": "Token ausente o inválido"},
                            "403": {"description": "El plan no pertenece a la empresa del usuario"},
                            "404": {"description": "Plan no encontrado"}
                        }
                    }
                },
                "/api/shipments/recurring/{recurring_id}/accept": {
                    "post": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Confirmar y activar un plan recurrente recibido",
                        "description": "Endpoint exclusivo para la empresa receptora del plan. Cambia el estado de pending_approval a active, lo hace visible en Odoo y genera el primer envío si start_date es hoy o anterior.",
                        "security": [{"BearerAuth": []}],
                        "parameters": [{"name": "recurring_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                        "responses": {
                            "200": {"description": "Plan recurrente confirmado y activado correctamente"},
                            "400": {"description": "El plan no está en estado pending_approval"},
                            "401": {"description": "Token ausente o inválido"},
                            "403": {"description": "Solo la empresa receptora puede confirmar este plan"},
                            "404": {"description": "Plan no encontrado"}
                        }
                    }
                },
                "/api/shipments/recurring/{recurring_id}/reject": {
                    "post": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Rechazar un plan recurrente recibido",
                        "description": "Endpoint exclusivo para la empresa receptora del plan. Cambia el estado de pending_approval a rejected sin activarlo en Odoo.",
                        "security": [{"BearerAuth": []}],
                        "parameters": [{"name": "recurring_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                        "responses": {
                            "200": {"description": "Plan recurrente rechazado"},
                            "400": {"description": "El plan no está en estado pending_approval"},
                            "401": {"description": "Token ausente o inválido"},
                            "403": {"description": "Solo la empresa receptora puede rechazar este plan"},
                            "404": {"description": "Plan no encontrado"}
                        }
                    }
                },
                "/api/shipments/recurring/{recurring_id}/trigger": {
                    "post": {
                        "tags": ["Envíos recurrentes B2B"],
                        "summary": "Generar manualmente un envío del plan",
                        "security": [{"BearerAuth": []}],
                        "parameters": [{"name": "recurring_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                        "responses": {
                            "201": {"description": "Envío individual generado manualmente con su propio código QR identificativo (qr_code en PNG Base64)"},
                            "400": {"description": "El plan está pendiente de confirmación, rechazado, cancelado o completado"},
                            "401": {"description": "Token ausente o inválido"},
                            "403": {"description": "El plan no pertenece a la empresa del usuario"},
                            "404": {"description": "Plan no encontrado"}
                        }
                    }
                }
            },
            "components": {
                "securitySchemes": {
                    "BearerAuth": {
                        "type": "http",
                        "scheme": "bearer",
                        "bearerFormat": "JWT"
                    }
                },
                "schemas": {
                    "Shipment": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer", "example": 15},
                            "name": {"type": "string", "example": "SHP-A1B2C3D4"},
                            "tracking_code": {"type": "string", "example": "8A7B6C5D4E3F"},
                            "qr_code": {"type": "string", "description": "Imagen PNG del código QR identificativo codificada en Base64"},
                            "sender_id": {"type": "integer", "example": 68},
                            "sender_name": {"type": "string", "example": "Empresa Demo S.L."},
                            "receiver_id": {"type": "integer", "example": 72},
                            "receiver_name": {"type": "string", "example": "Carlos Gomez"},
                            "delivery_address": {"type": "string", "example": "Avenida Diagonal 200, Barcelona"},
                            "weight": {"type": "number", "example": 2.5},
                            "time_slot": {"type": "string", "example": "morning"},
                            "status": {"type": "string", "enum": ["draft", "in_transit", "delivered", "cancelled"]},
                            "notes": {"type": "string"},
                            "sale_order_id": {"type": "integer", "nullable": True},
                            "recurring_id": {"type": "integer", "nullable": True},
                            "created_at": {"type": "string", "example": "2026-12-10 09:00:00"}
                        }
                    },
                    "Ticket": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "integer", "example": 4},
                            "name": {"type": "string", "example": "TCK-9F8E7D6C"},
                            "title": {"type": "string", "example": "Paquete retrasado"},
                            "description": {"type": "string", "example": "No ha llegado en la fecha prevista"},
                            "partner_id": {"type": "integer", "example": 68},
                            "partner_name": {"type": "string", "example": "Empresa Demo S.L."},
                            "shipment_id": {"type": "integer", "nullable": True, "example": 15},
                            "shipment_tracking_code": {"type": "string", "example": "8A7B6C5D4E3F"},
                            "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                            "status": {"type": "string", "enum": ["open", "in_progress", "resolved", "closed"]},
                            "response": {"type": "string", "description": "Respuesta redactada por el operario en Odoo"},
                            "responded_at": {"type": "string", "example": "2026-12-10 09:10:00"},
                            "responded_by": {"type": "string", "example": "Administrator"},
                            "created_at": {"type": "string", "example": "2026-12-10 08:45:00"}
                        }
                    }
                }
            }
        }
        return request.make_json_response(spec, status=200)

    @http.route('/api/docs', type='http', auth='public', methods=['GET'], csrf=False)
    def swagger_ui(self):
        html_content = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>SendTrack API - Swagger UI</title>
    <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5.11.0/swagger-ui.css" />
    <style>
        body { margin: 0; padding: 0; background: #fafafa; }
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@5.11.0/swagger-ui-bundle.js"></script>
    <script>
        window.onload = function() {
            SwaggerUIBundle({
                url: "/api/openapi.json",
                dom_id: '#swagger-ui',
                deepLinking: true,
                docExpansion: 'list',
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIBundle.SwaggerUIStandalonePreset
                ]
            });
        };
    </script>
</body>
</html>"""
        return request.make_response(html_content, headers=[('Content-Type', 'text/html; charset=utf-8')])