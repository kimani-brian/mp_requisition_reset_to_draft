{
    'name': 'Requisition (LPO) Reset to Draft',
    'version': '19.0.1.0.0',
    'category': 'Purchases',
    'summary': 'Reset to Draft on purchase requisitions while waiting for department approval',
    'description': """
Requisition (LPO) Reset to Draft
================================
Adds a "Reset to Draft" button to employee purchase requisitions
(top_requisition_management). The button is only available while the
requisition is in the Waiting Department Approval stage. Every other stage
(New, Approved, Purchase Order Created, Received, Cancelled) does not show it
and the server refuses the action.

Resetting returns the requisition to New, clears the approval progress so the
requisition goes through the full department approval chain again when it is
confirmed, and records the discarded approvals in the chatter.
""",
    'author': 'MobiPine Limited',
    'website': 'https://mobipine.com',
    'depends': ['top_requisition_management'],
    'data': [
        'views/employee_purchase_requisition_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
