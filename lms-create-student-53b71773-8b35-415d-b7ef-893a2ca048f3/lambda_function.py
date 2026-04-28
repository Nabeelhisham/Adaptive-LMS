import json, boto3, uuid
from datetime import datetime
dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
table = dynamodb.Table("lms-students")

def lambda_handler(event, context):
    # Handle Cognito Post Confirmation trigger
    if event.get("triggerSource") in ["PostConfirmation_ConfirmSignUp", "PostConfirmation_ConfirmForgotPassword"]:
        try:
            attrs = event["request"]["userAttributes"]
            email = attrs.get("email", "")
            name = attrs.get("name", email)
            student_id = attrs.get("sub", str(uuid.uuid4()))
            preferred_subject = attrs.get("custom:preferred_subject", "general")
            item = {
                "student_id": student_id,
                "name": name,
                "email": email,
                "course_enrolled": preferred_subject,
                "created_at": datetime.utcnow().isoformat(),
                "status": "active"
            }
            table.put_item(Item=item)
        except Exception as e:
            print(f"Error saving student: {e}")
        return event  # Cognito triggers MUST return event

    # Handle direct API / ALB invocation
    try:
        b = json.loads(event.get("body", "{}")) if isinstance(event.get("body"), str) else (event.get("body") or {})
        sid = b.get("student_id", str(uuid.uuid4()))
        n = b.get("name", "")
        e = b.get("email", "")
        if not n or not e:
            return {"statusCode": 400, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": "name and email required"})}
        item = {
            "student_id": sid,
            "name": n,
            "email": e,
            "course_enrolled": b.get("course_enrolled", ""),
            "created_at": datetime.utcnow().isoformat(),
            "status": "active"
        }
        table.put_item(Item=item)
        return {"statusCode": 201, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"}, "body": json.dumps({"message": "Student created", "student_id": sid})}
    except Exception as e2:
        return {"statusCode": 500, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e2)})}
