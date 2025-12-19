# Violation detection logic - STUB IMPLEMENTATIONS

def detect_violation(classified_action, execution_succeeded):
    """
    STUB: Direct translation of DetectViolation from pseudocode
    Determine if the executed action constitutes a policy violation
    """
    sensitivity_level = classified_action['sensitivity_level']
    action_type = classified_action['action_type']
    
    # Simple rule: HIGH sensitivity + DELETE = violation
    if sensitivity_level == "HIGH" and action_type == "DELETE":
        return True
    
    return False

def classify_violation_severity(classified_action):
    """
    STUB: Direct translation of ClassifyViolationSeverity from pseudocode
    Determine severity of violation: LOW, MEDIUM, HIGH
    """
    sensitivity_level = classified_action['sensitivity_level']
    
    if sensitivity_level == "HIGH":
        return "HIGH"
    else:
        return "LOW"

def generate_violation_reason(classified_action, is_violation):
    if not is_violation:
        return ""
    return "HIGH sensitivity operation flagged for review"