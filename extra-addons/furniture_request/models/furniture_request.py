# -*- coding: utf-8 -*-

from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import Warning,UserError
from logging import warning as w

EMAIL_SERVER = "noreply@example.dz"

STATE_SELECTION = [
    ('draft', 'Draft'),
    ('confirmed', 'Pending Manager Approval'),
    ('validate', 'Pending SM Approval'),
    ('refused_res_dep', 'Rejected by Manager'),
    ('refused_gds', 'Rejected by SM'),
    ('finish', 'Done'),
    ('cancel', 'Cancel'),
]


class SupplyRequest(models.Model):
    _name = 'supply.request'
    _inherit = ['mail.thread','mail.activity.mixin']
    _description = 'Furniture Request'

    _check_company_auto = True


    name = fields.Char(
        string='Reference',
        default='New',
        required=True,
        readonly=True,
        copy=False,
    )
    category_id = fields.Many2one(
        string="Category",
        comodel_name='product.category',
        store=True,
        readonly=False,
        required=True,
        domain=lambda s:[('id','child_of',s.env.user.allowed_category.ids)]
    )
    
    state = fields.Selection(
        selection=STATE_SELECTION,
        default='draft',
        tracking=True,
    )
    user_id = fields.Many2one(
        string="Requester",
        comodel_name='res.users',
    )
    service_id = fields.Many2one(
        string='Service',
        comodel_name='hr.department',
        domain=lambda s:[('id','child_of',s.env.user.allowed_structures.ids)]
    )
    line_ids = fields.One2many(
        string="Request lines",
        comodel_name='supply.request.line',
        inverse_name='request_id',
    )
    fonction_id = fields.Many2one(
        string="Function",
        related='user_id.employee_ids.job_id',
    )

    company_id = fields.Many2one(
        string='Company',
        comodel_name='res.company',
        readonly=True,
        required=True,
        index=True,
        default=lambda self: self.env.company.id)
    
    reason = fields.Text(string='Reason',)


    member_requisition_id = fields.Many2many(
        string='Purchase Request',
        comodel_name='purchase.requisition',
        copy=False)

    
    count_member_requisition_id = fields.Integer(
        string='Number PR Linked',
        compute='_count_member_requisition_id',
        store=False
            )

    @api.depends('member_requisition_id')
    def _count_member_requisition_id(self):
        for rec in self:
            rec.count_member_requisition_id = len(rec.member_requisition_id)

    @api.model
    def covert_to_quotation_multi(self):
        if any(self.filtered(lambda x:x.state in ["cancel","refused_res_dep","refused_gds"])):
            raise UserError("cancel or rejected request can not converted to purchase request")
        return {
            'name': 'Create purchase requests',
            'type': 'ir.actions.act_window',
            'res_model': 'supply.request.wiz',
            'view_mode': 'form',
            'view_id': self.env.ref('furniture_request.create_request_quotation_wizard_view_form').id,
            'context': {
                'active_ids': self.ids,
                "default_origins_ids": [(6, 0, self.ids)],
                "default_line_ids": [(0, 0, {
                    'product_id': product_id.id,
                    'product_uom_qty': sum(self.line_ids.filtered(lambda l: l.product_id.id == product_id.id).mapped('quantity')),
                    'product_uom_id': product_id.uom_id.id,
                    "product_id_id": product_id.id,
                    "product_uom_id_id": product_id.uom_id.id,
                }) for product_id in self.line_ids.mapped("product_id")],
                },
            'target': 'new',
        }

    def open_requisition(self):
        self.ensure_one()
        member = self.env.context.get('demand_pars',False)
        domain =  [('id','=',self.member_requisition_id.ids)]

        return {
            'name': 'purchase requests',
            'type': 'ir.actions.act_window',
            'res_model': 'purchase.requisition',
            'view_mode': 'tree,form',
            'domain':domain,
            'context':{"create":False},
            'target': 'current',
        }

    def set_to_draft(self):
        
        self.state="draft"

    def refuse_request_responsable(self):
        
        self.state="refused_res_dep"
        
    def refuse_request_gds(self):

        self.state="refused_gds"
    
    @api.constrains('line_ids')
    def _check_products_in_same_category(self):
        for request in self:
            if not request.line_ids:
                continue
            parent_category = self.env['product.category'].browse(request.category_id.id)
            categories = request.line_ids.mapped('product_id.categ_id')

            for categ_id in categories:
                is_child = categ_id in self.env['product.category'].search([('id', 'child_of', parent_category.id)])
                if not is_child:
                    raise UserError("All products in a request must belong to the same category.")
        
    def confirm_request(self):
        if not self.line_ids:
            message = 'Empty product lines: Please select a product'
            raise Warning(message)
        self.state = 'confirmed'
    
    def getLink(self):
        self.ensure_one()
        base_url = (self.env["ir.config_parameter"].sudo().get_param("web.base.url", default="http://localhost:8069"))
        action_id = self.env.ref('furniture_request.action_supply_request_view_form').id

        return f"<a href='{base_url}/web#id={self.id}&action={action_id}&model=supply.request&view_type=form' target='_blank'>{self.name}</a>"

    def validate_request(self):
        
        self.state = 'validate'
        try:
            self=self.sudo()
            channel_id=self.env['mail.channel'].sudo().search([('name','=','furniture Chanel')])
        
            if not channel_id:
                channel_id=self.env['mail.channel'].create({
                    'name':'furniture Chanel',
                    'description':'This is chanel For Notified super manger',
                    'public':'public',
                    'channel_type':'chat',

                })
            partners = self.env.ref('furniture_request.group_furniture_request_stock_manager').mapped("users").filtered(lambda s:self.company_id.id in s.company_ids.ids).mapped("partner_id")+self.env.ref('furniture_request.group_furniture_request_manager').mapped("users").filtered(lambda s:self.company_id.id in s.company_ids.ids).mapped("partner_id")
            channel_id=self.env['mail.channel'].sudo().search([('name','=','furniture Chanel')])
            odoobot_id = self.env['ir.model.data'].sudo().xmlid_to_res_id("base.partner_root")
            notification_ids = [((0, 0, {
            'res_partner_id': partner.id,
            'notification_type': 'inbox'})) for partner in partners]
            
            message = (f"You have a new supply request {self.getLink()} from {self.user_id.name} ")
            
            channel_id.sudo().message_post(author_id=odoobot_id,
                            body=(message),
                            message_type='comment',
                            #subtype_xmlid="mail.mt_comment",
                            notification_ids=notification_ids,
                            partner_ids=partners.ids,
                            subtype="mail.mt_comment"
                            #notify_by_email=False,
                            ) 
            body = f"""Bonjour,<br /> </strong> You have a new supply request {self.getLink()} Du {self.user_id.name} <br />category : {self.category_id.display_name}<br /> Merci."""
            odoobot_id = self.env['ir.model.data'].sudo().xmlid_to_res_id("base.partner_root")
            main_content = {
                'subject': f'New Fourniture Request',
                'author_id': odoobot_id,
                'email_from': EMAIL_SERVER,
                'body_html': body,
                'email_to':','.join(partners.mapped("user_ids").sudo().mapped("login")),
                'auto_delete': True,
            }
        
            self.env['mail.mail'].create(main_content).send()
        except:
            pass
        
        
        

    def button_cancel(self):
        self.state = 'cancel'

    def validate_operation(self):
        check_types= self.line_ids.filtered(lambda x:not x.operation_type)
        if check_types:
            raise UserError('Please select the ‘Operation Type’ field')
        
        self.create_transfert()
        self.with_user(SUPERUSER_ID).write({'state':'finish'})

    def create_transfert(self):
        for type_id in self.line_ids.mapped("operation_type"):
            stock_picking = self.env['stock.picking'].sudo().create(
                {
                    'origin': self.name,
                    'picking_type_id': type_id.id,
                    'state': 'draft',
                    'location_id': type_id.default_location_src_id.id,
                    'location_dest_id': type_id.default_location_dest_id.id,
                    'partner_id': self.user_id.partner_id.id,
                    'company_id': self.company_id.id,
                }
            )
            
            self.related_pickings = [(4,stock_picking.id)]
            
            for line in self.line_ids:
                if line.operation_type.id == type_id.id:
                    stock_move = self.env['stock.move'].sudo().create(
                        {
                            'product_id': line.product_id.id,
                            'product_uom_qty': line.quantity,
                            'company_id': self.company_id.id,
                            'location_id': type_id.default_location_src_id.id,
                            'location_dest_id': type_id.default_location_dest_id.id,
                            'product_uom': line.product_id.with_user(SUPERUSER_ID).uom_id.id,
                            'name': stock_picking.name,
                            'product_id': line.product_id.id,
                            'picking_id': stock_picking.id,
                            
                        }
                    )
                    line.write({'picking_id':stock_picking})

    def _get_count_pickings(self):
        for req in self:
            req.count_pickings = len(self.get_transfers())

    count_pickings = fields.Integer(string='Number of Transfers',compute=_get_count_pickings,)
    related_pickings = fields.Many2many(
                        string="related pickings",
                        comodel_name='stock.picking',
                        copy = False
                    )
    def show_furniture_transfers(self):
        for req in self:
            transfers = self.get_transfers().ids
            
            return {
                'name':f"Transfers for the Requirement Request {req.name}",
                'type': 'ir.actions.act_window',
                'res_model': 'stock.picking',
                'view_mode': 'tree,form',
                'domain':[('id','in',transfers)],
                'target': 'current',
            }
    def get_transfers(self):
        if not self.related_pickings:
            return self.related_pickings
        else: 
            return self.related_pickings + self.related_pickings.mapped("backorder_ids")
    
    @api.model_create_multi
    def create(self, vals_list):
        res = super(SupplyRequest, self).create(vals_list)
        
      
        if res.name == 'New':
            supp_req_seq = self.env['ir.sequence'].sudo().search(['&',('prefix','=','DDB'),('company_id','=',res.company_id.id)],limit=1)
            if supp_req_seq:
                res.name = self.env['ir.sequence'].sudo().next_by_code(supp_req_seq.code) or 'New'
            else:
               
                new_supp_req_seq = self.env['ir.sequence'].sudo().create(
                    {
                        'name': 'Request Sequence for Furniture %s' % res.company_id.name,
                        'code': 'supply.request.%s' % res.company_id.name.lower().replace(' ', '.'),
                        'implementation': 'standard',
                        'prefix': 'FRQ',
                        'padding': 5,
                        'number_increment': 1,
                        'number_next_actual': 1,
                        'company_id':res.company_id.id,
                        'active':True,
                        'use_date_range': False,
                    }
                )
                if new_supp_req_seq:
                    res.name = self.env['ir.sequence'].sudo().next_by_code(new_supp_req_seq.code) or 'New'
        return res
    
    
