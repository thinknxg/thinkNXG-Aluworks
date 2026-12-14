# Approval workflows (1.24.0)

Every approval in thinkNXG Aluworks now runs on a native thinkNXG (thinkNXG) **Workflow**. This page records what was there before, what replaced it and how to work with it.

## What existed before

| Document | How approval worked |
|---|---|
| NXG Product Configuration | An `approve()` method, a whitelisted API and a custom *Approve* button |
| NXG Estimate | `submit_for_approval`, `approve`, `reject` methods, three whitelisted APIs and custom buttons |
| NXG Quotation | `request_approval` and `approve` methods, two APIs, a hard-coded approver role list; no way to refuse an approval |
| NXG Project BOQ | A hand-built engine: a transition table, a role table, a `_go()` method and an `act` API |
| NXG Project Budget | The same engine, copied |
| NXG Project Revision | The same engine, copied |
| NXG BOQ Revision Request | The same engine, copied; approval also applied the revision |
| NXG Budget Revision Request | The same engine, copied; approval also applied the revision |

Five separate engines and three one-off approvals did the same job, each with its own role checks and no shared history.

## What replaced them

- One Workflow per document, created on install and on every migrate. The state field is the document's existing **status**, so no data is migrated: every state keeps the name it had.
- Moves, roles and conditions are Workflow data. A site administrator can read them on the Workflow form. The Purchase Manager's BOQ limit is a transition condition that reads *BOQ Amount a Purchase Manager May Approve* in NXG Aluworks Settings.
- thinkNXG records each action as a Workflow comment on the document and keeps a Workflow Action for the next approvers. No workflow email is sent.
- The business rules stay in the documents and run when the state changes: a BOQ cannot go for approval with unpriced items, a rejection needs a reason, a revised document logs the old total, an approved estimate supersedes the earlier one, an approved revision request is applied. Approval tracking fields (`prepared_by`, `checked_by`, `approved_by`, `approved_on`, `rejected_by`, `rejection_reason`) are set by the same rules.
- *Reject* and *Revise* ask for a reason in a prompt before the action runs, then save it on the document.
- A state that follows the data (Draft or Configured, Draft or Costed) is still worked out by the document; it is written after the save, outside the workflow.
- Programs (the demo loader, tests, jobs) take an action with `thinknxg_aluworks.workflows.service.apply(doctype, name, action)`, which goes through thinkNXG's own engine, so roles and history apply.

Not approvals, so unchanged: issuing, accepting or rejecting a Quotation for the customer, *Create Material Request* on a BOQ, closing a budget, and the operational statuses of production, quality, dispatch, installation, warranty and service.

**New:** a manager can now *Send Back* a Quotation that is waiting for approval. Before, there was no way to refuse it.

## The workflows

### NXG Product Configuration

Workflow **NXG Product Configuration Approval**. States: Draft, Configured, Approved, Superseded.

| From | Action | To | Who |
|---|---|---|---|
| Configured | Approve | Approved | Design Engineer, Estimation Engineer |

### NXG Estimate

Workflow **NXG Estimate Approval**. States: Draft, Costed, Submitted, Approved, Rejected, Superseded.

| From | Action | To | Who |
|---|---|---|---|
| Costed | Submit for Approval | Submitted | Costing Manager, Estimation Engineer |
| Costed | Approve | Approved | Costing Manager |
| Submitted | Approve | Approved | Costing Manager |
| Costed | Reject | Rejected | Costing Manager |
| Submitted | Reject | Rejected | Costing Manager |

### NXG Quotation

Workflow **NXG Quotation Approval**. States: Draft, Pending Approval, Approved, Issued, Accepted, Rejected, Expired, Superseded.

| From | Action | To | Who |
|---|---|---|---|
| Draft | Request Approval | Pending Approval | Sales Executive, Sales Manager |
| Pending Approval | Approve | Approved | Sales Manager |
| Pending Approval | Send Back | Draft | Sales Manager |

### NXG Project BOQ

Workflow **NXG Project BOQ Approval**. States: Draft, Pending Review, Pending Approval, Approved, Rejected, Material Request Created, Partially Procured, Completed, Cancelled.

| From | Action | To | Who |
|---|---|---|---|
| Draft | Send for Review | Pending Review | Design Engineer, Project Manager, Purchase Manager, Management User |
| Pending Review | Send for Approval | Pending Approval | Project Manager, Management User |
| Pending Approval | Approve | Approved | Management User, Purchase Manager (Purchase Manager only up to the limit in NXG Aluworks Settings) |
| Pending Review | Reject | Rejected | Project Manager, Management User |
| Pending Approval | Reject | Rejected | Project Manager, Management User |
| Rejected | Reopen | Draft | Design Engineer, Project Manager, Purchase Manager, Management User |
| Approved | Revise | Draft | Design Engineer, Project Manager, Purchase Manager, Management User |
| Draft | Cancel | Cancelled | Design Engineer, Project Manager, Purchase Manager, Management User |
| Pending Review | Cancel | Cancelled | Design Engineer, Project Manager, Purchase Manager, Management User |
| Pending Approval | Cancel | Cancelled | Design Engineer, Project Manager, Purchase Manager, Management User |
| Approved | Cancel | Cancelled | Design Engineer, Project Manager, Purchase Manager, Management User |
| Rejected | Cancel | Cancelled | Design Engineer, Project Manager, Purchase Manager, Management User |

### NXG Project Budget

Workflow **NXG Project Budget Approval**. States: Draft, Pending Review, Pending Approval, Approved, Rejected, Closed, Cancelled.

| From | Action | To | Who |
|---|---|---|---|
| Draft | Send for Review | Pending Review | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Review | Send for Approval | Pending Approval | Accounts User, Management User |
| Pending Approval | Approve | Approved | Management User |
| Pending Review | Reject | Rejected | Accounts User, Management User |
| Pending Approval | Reject | Rejected | Accounts User, Management User |
| Rejected | Reopen | Draft | Project Manager, Costing Manager, Accounts User, Management User |
| Approved | Revise | Draft | Project Manager, Costing Manager, Accounts User, Management User |
| Approved | Close | Closed | Project Manager, Costing Manager, Accounts User, Management User |
| Draft | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Review | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Approval | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Approved | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Rejected | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |

### NXG Project Revision

Workflow **NXG Project Revision Approval**. States: Draft, Pending Approval, Approved, Rejected, Closed, Cancelled.

| From | Action | To | Who |
|---|---|---|---|
| Draft | Send for Approval | Pending Approval | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Approval | Approve | Approved | Management User |
| Pending Approval | Reject | Rejected | Management User |
| Rejected | Reopen | Draft | Project Manager, Costing Manager, Accounts User, Management User |
| Approved | Close | Closed | Project Manager, Costing Manager, Accounts User, Management User |
| Draft | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Approval | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Rejected | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Approved | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |

### NXG BOQ Revision Request

Workflow **NXG BOQ Revision Request Approval**. States: Draft, Pending Approval, Applied, Rejected, Cancelled.

| From | Action | To | Who |
|---|---|---|---|
| Draft | Send for Approval | Pending Approval | Project Manager, Purchase Manager, Design Engineer, Management User |
| Pending Approval | Approve | Applied | Management User, Purchase Manager |
| Pending Approval | Reject | Rejected | Management User, Purchase Manager |
| Rejected | Reopen | Draft | Project Manager, Purchase Manager, Design Engineer, Management User |
| Draft | Cancel | Cancelled | Project Manager, Purchase Manager, Design Engineer, Management User |
| Pending Approval | Cancel | Cancelled | Project Manager, Purchase Manager, Design Engineer, Management User |
| Rejected | Cancel | Cancelled | Project Manager, Purchase Manager, Design Engineer, Management User |

### NXG Budget Revision Request

Workflow **NXG Budget Revision Request Approval**. States: Draft, Pending Approval, Applied, Rejected, Cancelled.

| From | Action | To | Who |
|---|---|---|---|
| Draft | Send for Approval | Pending Approval | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Approval | Approve | Applied | Management User |
| Pending Approval | Reject | Rejected | Management User |
| Rejected | Reopen | Draft | Project Manager, Costing Manager, Accounts User, Management User |
| Draft | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Pending Approval | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |
| Rejected | Cancel | Cancelled | Project Manager, Costing Manager, Accounts User, Management User |

Administrators ("thinkNXG Administrator", "System Manager") may take every action. Self-approval is allowed, as before.

## Roll-out

1. Pull the branch and run `bench --site <site> migrate`. The workflows are created and activated; existing documents keep their status.
2. If a site already has its **own active Workflow** on one of these documents, it is left alone and reported in the migrate log. Deactivate it if you want the standard one, then migrate again.
3. A workflow that an administrator edited is not overwritten. To return to the standard one, delete that Workflow and migrate.
4. To change who may take an action, edit the Workflow (Workflow > transitions). Permissions on the document still decide who can open and save it, so a role that approves also needs write access.
