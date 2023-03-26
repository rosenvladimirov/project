# -*- coding: utf-8 -*-
import time

from odoo import http, tools, _
from odoo.http import request
from odoo.addons.web.controllers.main import ensure_db
import json

import logging

_logger = logging.getLogger(__name__)


class WebsiteWorkorder(http.Controller):

    # give access token and return path
    # [server url]/workorder/get_path?access_token=[token]
    @http.route(['/workorder/get_path'], type='http', auth="public", website=True, csrf=False)
    def workorder_get_path(self, access_token=None, **post):
        workorder_id = request.env['mrp.workorder'].sudo().search([('access_token', '=', access_token)])
        if workorder_id and workorder_id.path:
            return json.dumps({'result': {
                'path': workorder_id.path,
            }})
        return json.dumps({'error': {
                'title': _('No information'),
                'message': 'In search work order is not filled pathway!!!'
            }})
