# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Timesheet Task Type',
    'summary': """
        Added task type configuration in product""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/project',
    'depends': [
        'product',
        'sale_timesheet',
    ],
    'data': [
        'views/product_views.xml',
    ],
    'demo': [
    ],
}
