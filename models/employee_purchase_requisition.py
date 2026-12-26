from odoo import _, models
from odoo.exceptions import UserError


class EmployeePurchaseRequisition(models.Model):
    _inherit = 'employee.purchase.requisition'

    def action_reset_to_draft(self):
        """Send requisitions back to New while they wait for department approval."""
        invalid = self.filtered(lambda r: r.state != 'waiting_department_approval')
        if invalid:
            raise UserError(_(
                "Reset to Draft is only available while a requisition is waiting "
                "for department approval. Not allowed for: %s",
                ", ".join(invalid.mapped('name')),
            ))
        for req in self:
            req._post_reset_to_draft_note()
            # Approval history is cleared with sudo: Requisition Users can read
            # it but not delete it, and action_confirm_requisition would fail
            # on their next Confirm if old rows were left behind.
            req.sudo().approval_history_ids.unlink()
            req.write({
                'state': 'new',
                'approval_step': 0,
                'manager_id': False,
                'department_approval_date': False,
                'confirmed_date': False,
            })
        return True

    def _post_reset_to_draft_note(self):
        self.ensure_one()
        approvals = [
            _("Step %(step)s approved by %(user)s", step=h.level_sequence, user=h.approver_id.name)
            for h in self.approval_history_ids.sorted('level_sequence')
        ]
        body = _(
            "Reset to Draft by %(user)s while waiting for department approval "
            "(pending approver: %(pending)s).",
            user=self.env.user.name,
            pending=self.pending_approver_id.name or _("none"),
        )
        if approvals:
            body += "<br/>" + _("Approvals discarded:") + "<br/>" + "<br/>".join(approvals)
        self.message_post(body=body)
