"""seed all lookup tables

Revision ID: 005
Revises: 004
Create Date: 2025-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Table references for bulk_insert / bulk delete
project_roles_table = sa.table(
    "project_roles",
    sa.column("code", sa.String),
    sa.column("label", sa.String),
    sa.column("can_write_issues", sa.Boolean),
    sa.column("can_manage_members", sa.Boolean),
    sa.column("can_delete_project", sa.Boolean),
    sa.column("sort_order", sa.Integer),
)

issue_statuses_table = sa.table(
    "issue_statuses",
    sa.column("code", sa.String),
    sa.column("label", sa.String),
    sa.column("is_terminal", sa.Boolean),
    sa.column("sort_order", sa.Integer),
)

issue_priorities_table = sa.table(
    "issue_priorities",
    sa.column("code", sa.String),
    sa.column("label", sa.String),
    sa.column("sort_order", sa.Integer),
    sa.column("color_hex", sa.String),
)

issue_history_fields_table = sa.table(
    "issue_history_fields",
    sa.column("code", sa.String),
    sa.column("label", sa.String),
    sa.column("value_type", sa.String),
    sa.column("notes", sa.String),
)


def upgrade() -> None:
    op.bulk_insert(
        project_roles_table,
        [
            {
                "code": "PROJECT_MANAGER",
                "label": "Project Manager",
                "can_write_issues": True,
                "can_manage_members": True,
                "can_delete_project": True,
                "sort_order": 1,
            },
            {
                "code": "DEVELOPER",
                "label": "Developer",
                "can_write_issues": True,
                "can_manage_members": False,
                "can_delete_project": False,
                "sort_order": 2,
            },
            {
                "code": "VIEWER",
                "label": "Viewer",
                "can_write_issues": False,
                "can_manage_members": False,
                "can_delete_project": False,
                "sort_order": 3,
            },
        ],
    )

    op.bulk_insert(
        issue_statuses_table,
        [
            {"code": "TODO", "label": "To Do", "is_terminal": False, "sort_order": 1},
            {
                "code": "IN_PROGRESS",
                "label": "In Progress",
                "is_terminal": False,
                "sort_order": 2,
            },
            {
                "code": "IN_REVIEW",
                "label": "In Review",
                "is_terminal": False,
                "sort_order": 3,
            },
            {
                "code": "BLOCKED",
                "label": "Blocked",
                "is_terminal": False,
                "sort_order": 4,
            },
            {"code": "DONE", "label": "Done", "is_terminal": True, "sort_order": 5},
        ],
    )

    op.bulk_insert(
        issue_priorities_table,
        [
            {
                "code": "CRITICAL",
                "label": "Critical",
                "sort_order": 1,
                "color_hex": "#DC2626",
            },
            {
                "code": "HIGH",
                "label": "High",
                "sort_order": 2,
                "color_hex": "#D97706",
            },
            {
                "code": "MEDIUM",
                "label": "Medium",
                "sort_order": 3,
                "color_hex": "#2563EB",
            },
            {
                "code": "LOW",
                "label": "Low",
                "sort_order": 4,
                "color_hex": "#6B7280",
            },
        ],
    )

    op.bulk_insert(
        issue_history_fields_table,
        [
            {
                "code": "title",
                "label": "Title",
                "value_type": "text",
                "notes": "Plain text",
            },
            {
                "code": "description",
                "label": "Description",
                "value_type": "text",
                "notes": "Markdown",
            },
            {
                "code": "status_code",
                "label": "Status",
                "value_type": "lookup",
                "notes": "Resolves via issue_statuses",
            },
            {
                "code": "priority_code",
                "label": "Priority",
                "value_type": "lookup",
                "notes": "Resolves via issue_priorities",
            },
            {
                "code": "assignee_id",
                "label": "Assignee",
                "value_type": "user",
                "notes": "Resolve UUID to display_name",
            },
            {
                "code": "due_date",
                "label": "Due Date",
                "value_type": "date",
                "notes": "ISO 8601 date string",
            },
            {
                "code": "story_points",
                "label": "Story Points",
                "value_type": "number",
                "notes": "Integer string",
            },
            {
                "code": "tags",
                "label": "Tags",
                "value_type": "text",
                "notes": "Comma-separated list",
            },
        ],
    )


def downgrade() -> None:
    op.execute(issue_history_fields_table.delete())
    op.execute(issue_priorities_table.delete())
    op.execute(issue_statuses_table.delete())
    op.execute(project_roles_table.delete())
