
from google.adk.tools import ToolContext

from aegis.state import incident_state


def initialize_incident(
    incident_id: str,
    original_report: str,
    tool_context: ToolContext
) -> dict:
    """
    Initialize a new emergency incident in session state.

    Args:
        incident_id: Unique identifier for the incident.
        original_report: Original emergency report.

    Returns:
        Incident initialization status.
    """

    if incident_state.get_incident(tool_context.state) is not None:
        return {
            "status": "error",
            "message": "An incident already exists in this session."
        }

    incident_state.initialize_incident(
        tool_context.state,
        incident_id=incident_id,
        original_report=original_report,
    )

    return {
        "status": "success",
        "message": "Incident initialized successfully.",
        "incident_id": incident_id
    }


def get_incident(
    tool_context: ToolContext
) -> dict:
    """
    Retrieve the current incident information.
    """

    incident = incident_state.get_incident(tool_context.state)

    if incident is None:
        return {
            "status": "error",
            "message": "No active incident found."
        }

    return {
        "status": "success",
        "incident": incident
    }


def update_incident_status(
    status: str,
    tool_context: ToolContext
) -> dict:
    """
    Update the current incident status.

    Args:
        status: New incident status.
    """

    try:
        incident_state.update_incident_status(tool_context.state, status)
    except ValueError as exc:
        msg = str(exc)
        if "No incident" in msg:
            msg = "No active incident found."
        elif "Invalid incident status" in msg:
            msg = "Invalid incident status."
        return {
            "status": "error",
            "message": msg
        }

    return {
        "status": "success",
        "updated_status": status
    }


def record_incident_action(
    agent_name: str,
    action: str,
    tool_context: ToolContext
) -> dict:
    """
    Record an action performed by an AEGIS agent.

    Args:
        agent_name: Name of the agent performing the action.
        action: Description of the action.
    """

    try:
        incident_state.add_incident_action(
            tool_context.state,
            {
                "agent": agent_name,
                "action": action
            }
        )
    except ValueError:
        return {
            "status": "error",
            "message": "No active incident found."
        }

    return {
        "status": "success",
        "message": "Incident action recorded."
    }


def get_sentinel_assessment(
    tool_context: ToolContext
) -> dict:
    """
    Retrieve SENTINEL's structured intelligence assessment.
    """

    assessment = tool_context.state.get("sentinel_assessment")
    if assessment is None:
        incident = incident_state.get_incident(tool_context.state)
        if incident is not None:
            assessment = incident.get("sentinel_assessment")

    if assessment is None:
        return {
            "status": "error",
            "message": "SENTINEL assessment is not available."
        }

    return {
        "status": "success",
        "assessment": assessment
    }
