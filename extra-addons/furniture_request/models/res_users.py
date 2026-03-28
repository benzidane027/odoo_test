from odoo import api, fields, models
from odoo.exceptions import UserError

from logging import warning as w

class UserFurniture(models.Model):
    _inherit = 'res.users'

    show_furniture_tab = fields.Boolean('show show_furniture tab',compute='_compute_furniture_requirement')
    
    allowed_category=fields.Many2many(
        comodel_name='product.category',
        relation='product_category_furniture_res_users_rel',
        string='Category')

    allowed_structures=fields.Many2many(
        comodel_name='hr.department',
        relation='hr_structures_furniture_res_users_rel',
        string='Structure')
    
    allowed_operation = fields.Many2many(
        comodel_name='stock.picking.type',
        domain="[('code','=','outgoing')]",
        relation='stock_operation_furniture_res_users_rel',
        string='Operation')
    
    @api.depends("groups_id","groups_id.users","groups_count")
    def _compute_furniture_requirement(self):
        for user in self:
            user.show_furniture_tab  = user.has_group('furniture_request.group_base_furniture_request')
            
           