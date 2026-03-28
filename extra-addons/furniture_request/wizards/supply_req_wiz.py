from odoo import models , fields , api

from logging import warning as w
from odoo.exceptions import Warning,UserError


class SupplyRequestWiz(models.TransientModel):
    _name = 'supply.request.wiz.line'

    product_id_id = fields.Integer(
        string='Product ID',
    )
    product_uom_id_id = fields.Integer(
        string='Product Uom ID',
    )
    
    product_id = fields.Many2one(
        string='Product',
        comodel_name='product.product',
    )
    product_uom_qty = fields.Float(
        string='Quantity',
    )
    product_uom_id = fields.Many2one('uom.uom', string='Udm')
    
    supply_request_wiz_id = fields.Many2one(
        string='Supply Request Wiz',
        comodel_name='supply.request.wiz',
        ondelete='cascade'
    )

class SupplyRequestWiz(models.TransientModel):
    _name = 'supply.request.wiz'

    origins_ids=fields.Many2many(
        string='Origins',
        comodel_name='supply.request'
    )

    line_ids = fields.One2many(
        string='Line of demand',
        comodel_name='supply.request.wiz.line',
        inverse_name='supply_request_wiz_id',
    )

    picking_type_id = fields.Many2one(
        string='Reception in',
        comodel_name='stock.picking.type',
        domain=lambda self:[("code","=",'incoming')]
    )

    def covert_to_quotation_multi(self,open_after_create=True):
        quotation_obj = self.env['purchase.requisition']
        
        
        if not self.line_ids:
            raise UserError("The furniture request contains no lines.")
        
        vals = {
            'origin': "furniture request",
            'user_id': self.env.user.id,
            'company_id': self.env.user.company_id.id,
            'picking_type_id': self.picking_type_id.id,
            'line_ids': [(0, 0, {
                'product_id': line.product_id_id,
                'product_qty': line.product_uom_qty,
                'product_uom_id': line.product_uom_id_id
                
            }) for line in self.line_ids]}
        
        quotation = quotation_obj.create(vals)
        if quotation:
            for rec in self.origins_ids:
                if set(quotation.line_ids.mapped('product_id').ids).intersection(set(rec.line_ids.mapped('product_id').ids)):
                    rec.member_requisition_id = [(4,quotation.id)]
                return {
                    'name': 'purchase requisition',
                    'type': 'ir.actions.act_window',
                    'res_model': 'purchase.requisition',
                    'view_mode': 'tree,form',
                    'domain':[('id','=',quotation.id)],
                    'context':{"create":False},
                    'target': 'current',
                }
        else:
            raise UserError("An error occurred while creating the purchase request.")
        

class SupplyRequestWiz(models.TransientModel):
    _name = 'supply.request.update.qty'

    product_uom_qty = fields.Float(
        string='Quantité',
        tracking=True,
    )

    def update_quantity(self):
        active_id = self.env.context.get('active_id')
        if not active_id:
            raise UserError("No active furniture requests found.")
        if self.product_uom_qty <= 0:
            raise UserError("The quantity must be greater than zero.")
        supply_request = self.env['supply.request.line'].browse(active_id)
        supply_request.quantity = self.product_uom_qty

