from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import Warning,UserError
from logging import warning as w

class SupplyRequestLine(models.Model):

    _name = 'supply.request.line'
    _description = 'Requirement Request Line'

    def default_operation_type(self):
        
        return [('code','=','outgoing')]
    
    request_id = fields.Many2one(string="Requirement Request", comodel_name='supply.request', )
    product_id = fields.Many2one(string="Product", comodel_name='product.product', required=True,)
    product_category_id = fields.Many2one(string="Category",related="product_id.categ_id")
    product_uom = fields.Many2one(related="product_id.uom_id", string='Udm')
    quantity = fields.Float(string="Qty", required=True,Tracking=True,)
    picking_id = fields.Many2one(string='Transfer', comodel_name='stock.picking',)
    operation_type = fields.Many2one(
            string="Operation Type",
            comodel_name='stock.picking.type',
            domain=lambda s:s.default_operation_type()
            )
    
    qty_available =fields.Float(string="Quantity in Stock", compute="compute_qtys")

    @api.onchange("product_id")
    def compute_qtys(self):
        for line in self:
            line.qty_available = line.product_id.qty_available
    
    def update_quantity(self):
        return {
            'name': 'Update Quantity',
            'type': 'ir.actions.act_window',
            'res_model': 'supply.request.update.qty',
            'view_mode': 'form',
            'view_id': self.env.ref('furniture_request.update_qty_wizard_view_form').id,
            'context': {
                'active_ids': self.ids,
                "default_product_uom_qty": self.quantity,
                },
            'target': 'new',
        }
    
