# -*- coding: utf-8 -*-
{
    'name': 'furniture request',
    'summary': 'Requirement Requests Managemen',
    'version': '13.0',
    'author': 'amine',
    'contributors': [
        "1.benzidane Amine",
    ],
    'depends': [
        'base',
        'stock',
        'purchase_requisition',
        ''
        'hr'
    ],
    'data': [

        # Security
        'security/security.xml',
        'security/ir.model.access.csv',

        # Reports
        'reports/furniture_request_report.xml',

        # Wizards
        'wizards/supply_req_wiz.xml',

        # Views
        'views/furniture_request.xml',
        'views/res_users.xml',

        # Data
        'data/supply_request_data.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': True,
    'sequence': 1,
}
