from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestRequisitionResetToDraft(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Users = cls.env['res.users'].with_context(no_reset_password=True)
        head = cls.env.ref('top_requisition_management.employee_requisition_head')
        user_group = cls.env.ref('top_requisition_management.employee_requisition_user')
        internal = cls.env.ref('base.group_user')
        cls.approver_1 = Users.create({
            'name': 'RTD Approver 1', 'login': 'rtd_appr1',
            'group_ids': [Command.link(internal.id), Command.link(head.id)],
        })
        cls.approver_2 = Users.create({
            'name': 'RTD Approver 2', 'login': 'rtd_appr2',
            'group_ids': [Command.link(internal.id), Command.link(head.id)],
        })
        cls.requester = Users.create({
            'name': 'RTD Requester', 'login': 'rtd_requester',
            'group_ids': [Command.link(internal.id), Command.link(user_group.id)],
        })
        cls.responsible = Users.create({'name': 'RTD Responsible', 'login': 'rtd_resp'})
        cls.department = cls.env['hr.department'].create({
            'name': 'RTD Department',
            'requisition_approver_ids': [
                (0, 0, {'user_id': cls.approver_1.id, 'sequence': 10}),
                (0, 0, {'user_id': cls.approver_2.id, 'sequence': 20}),
            ],
        })
        cls.employee = cls.env['hr.employee'].create({
            'name': 'RTD Employee', 'department_id': cls.department.id,
        })
        cls.product = cls.env['product.template'].create({
            'name': 'RTD Product', 'type': 'consu',
        }).product_variant_id
        cls.vendor = cls.env['res.partner'].create({'name': 'RTD Vendor'})

    def _requisition(self):
        req = self.env['employee.purchase.requisition'].create({
            'employee_id': self.employee.id,
            'user_id': self.responsible.id,
        })
        self.env['requisition.order'].create({
            'requisition_product_id': req.id,
            'requisition_type': 'purchase_order',
            'product_id': self.product.id,
            'partner_id': self.vendor.id,
            'quantity': 1,
        })
        return req

    def test_reset_from_waiting_department_approval(self):
        req = self._requisition()
        req.action_confirm_requisition()
        self.assertEqual(req.state, 'waiting_department_approval')
        req.with_user(self.approver_1).action_department_approval()
        self.assertEqual(req.approval_step, 2)
        self.assertTrue(req.approval_history_ids)

        req.action_reset_to_draft()

        self.assertEqual(req.state, 'new')
        self.assertEqual(req.approval_step, 0)
        self.assertFalse(req.approval_history_ids)
        self.assertFalse(req.pending_approver_id)
        self.assertFalse(req.department_approval_date)
        self.assertFalse(req.manager_id)
        self.assertIn('RTD Approver 1', req.message_ids[0].body)

    def test_reconfirm_runs_full_chain_again(self):
        req = self._requisition()
        req.action_confirm_requisition()
        req.with_user(self.approver_1).action_department_approval()
        req.action_reset_to_draft()
        req.action_confirm_requisition()
        self.assertEqual(req.approval_step, 1)
        self.assertEqual(req.pending_approver_id, self.approver_1)
        req.with_user(self.approver_1).action_department_approval()
        req.with_user(self.approver_2).action_department_approval()
        self.assertEqual(req.state, 'approved')

    def test_reset_refused_in_other_states(self):
        req = self._requisition()
        with self.assertRaises(UserError):
            req.action_reset_to_draft()
        req.action_confirm_requisition()
        req.with_user(self.approver_1).action_department_approval()
        req.with_user(self.approver_2).action_department_approval()
        self.assertEqual(req.state, 'approved')
        with self.assertRaises(UserError):
            req.action_reset_to_draft()
        for state in ('purchase_order_created', 'received', 'cancelled'):
            req.state = state
            with self.assertRaises(UserError):
                req.action_reset_to_draft()
            self.assertEqual(req.state, state)

    def test_requester_can_reset_and_reconfirm_after_approvals(self):
        req = self._requisition()
        req.confirm_id = self.requester
        req.with_user(self.requester).action_confirm_requisition()
        req.with_user(self.approver_1).action_department_approval()
        self.assertTrue(req.approval_history_ids)

        req.with_user(self.requester).action_reset_to_draft()
        self.assertEqual(req.state, 'new')
        self.assertFalse(req.approval_history_ids)

        req.with_user(self.requester).action_confirm_requisition()
        self.assertEqual(req.state, 'waiting_department_approval')
        self.assertEqual(req.approval_step, 1)

    def test_button_only_visible_when_waiting_department_approval(self):
        Requisition = self.env['employee.purchase.requisition'].with_user(self.requester)
        arch = Requisition.get_view(view_type='form')['arch']
        self.assertIn('action_reset_to_draft', arch)
        self.assertIn("state != 'waiting_department_approval'", arch)
