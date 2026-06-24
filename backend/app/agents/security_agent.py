"""
Security Agent — validates permissions before any candidate data operation.
Enforces RBAC rules at the agent layer.
"""
from typing import Dict, Any, Optional
from app.models.user import UserRole

ROLE_PERMISSIONS = {
    UserRole.admin: {
        "can_view_all_candidates": True,
        "can_view_by_department": True,
        "can_update_candidates": True,
        "can_delete_candidates": True,
        "can_view_audit_logs": True,
        "can_manage_users": True,
        "can_send_emails": True,
        "can_schedule_interviews": True,
        "can_view_salary": True,
        "allowed_departments": "__all__",
    },
    UserRole.hr: {
        "can_view_all_candidates": True,
        "can_view_by_department": True,
        "can_update_candidates": True,
        "can_delete_candidates": False,
        "can_view_audit_logs": True,
        "can_manage_users": False,
        "can_send_emails": True,
        "can_schedule_interviews": True,
        "can_view_salary": True,
        "allowed_departments": "__all__",
    },
    UserRole.recruiter: {
        "can_view_all_candidates": True,
        "can_view_by_department": True,
        "can_update_candidates": True,
        "can_delete_candidates": False,
        "can_view_audit_logs": False,
        "can_manage_users": False,
        "can_send_emails": True,
        "can_schedule_interviews": True,
        "can_view_salary": False,
        "allowed_departments": "__all__",
    },
    UserRole.backend_interviewer: {
        "can_view_all_candidates": False,
        "can_view_by_department": True,
        "can_update_candidates": False,
        "can_delete_candidates": False,
        "can_view_audit_logs": False,
        "can_manage_users": False,
        "can_send_emails": False,
        "can_schedule_interviews": False,
        "can_view_salary": False,
        "allowed_departments": ["Backend Engineering", "AI/ML", "Data Science", "DevOps"],
    },
    UserRole.frontend_interviewer: {
        "can_view_all_candidates": False,
        "can_view_by_department": True,
        "can_update_candidates": False,
        "can_delete_candidates": False,
        "can_view_audit_logs": False,
        "can_manage_users": False,
        "can_send_emails": False,
        "can_schedule_interviews": False,
        "can_view_salary": False,
        "allowed_departments": ["Frontend Engineering"],
    },
}


class SecurityAgent:
    name = "SecurityAgent"
    description = "Validates permissions before any candidate data access"

    def check_permission(self, user_role: str, action: str, department: Optional[str] = None) -> Dict[str, Any]:
        perms = ROLE_PERMISSIONS.get(user_role, {})
        if not perms:
            return {"allowed": False, "reason": f"Unknown role: {user_role}"}

        allowed = perms.get(action, False)

        if not allowed:
            return {
                "allowed": False,
                "reason": f"Role '{user_role}' does not have permission for '{action}'",
            }

        # Check department restriction
        if department and department != "__all__":
            allowed_depts = perms.get("allowed_departments", [])
            if allowed_depts != "__all__" and department not in allowed_depts:
                return {
                    "allowed": False,
                    "reason": f"Role '{user_role}' cannot access {department} candidates",
                }

        return {"allowed": True}

    def can_view_candidate(self, user_role: str, candidate_department: str) -> Dict[str, Any]:
        perms = ROLE_PERMISSIONS.get(user_role, {})
        if not perms:
            return {"allowed": False, "reason": "Unknown role"}

        if perms.get("can_view_all_candidates"):
            return {"allowed": True}

        allowed_depts = perms.get("allowed_departments", [])
        if allowed_depts == "__all__" or candidate_department in allowed_depts:
            return {"allowed": True}

        return {
            "allowed": False,
            "reason": f"You can only view {allowed_depts} candidates",
        }

    def get_role_permissions(self, user_role: str) -> Dict[str, Any]:
        return ROLE_PERMISSIONS.get(user_role, {})

    def filter_sensitive_fields(self, candidate_data: dict, user_role: str) -> dict:
        """Remove sensitive fields based on role."""
        if user_role not in (UserRole.hr, UserRole.admin):
            candidate_data.pop("salary_expectation", None)
        return candidate_data


security_agent = SecurityAgent()
