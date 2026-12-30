# -*- coding: utf-8 -*-
{
    'name': "hospital_system",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',
    'license': 'LGPL-3',

    # any module necessary for this one to work correctly
    'depends': ['base', 'account','mail','portal','website'],

    # always loaded
'data': [
    'security/security.xml',
    'security/ir.model.access.csv',

    # Root Menu must load first
    'views/menu_root.xml',

    'views/admission_view.xml',
    'data/doctor_sequence.xml',
    'data/surgery_doctor_email_template.xml',
    'data/surgery_patient_email_template.xml',

    'wizard/surgery_details_wizard_views.xml',
    'views/views.xml',
    'views/templates.xml',
    'views/portal_templates.xml',
    'views/portal_appointment_templates.xml',

    'views/surgery_views.xml',
    'views/doctor_views.xml',
    'views/res_users_views.xml',
    'views/patient_view.xml',
    'views/portal_patient_templates.xml',

    'data/patients_sequence.xml',
    'data/appointment_sequence.xml',
    'data/time_slot_data.xml',

    'views/appointment_views.xml',
    'views/lab_views.xml',
    'views/billing_menu.xml',
    'views/menu.xml',
],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'application': True,
    'installable': True,
}
