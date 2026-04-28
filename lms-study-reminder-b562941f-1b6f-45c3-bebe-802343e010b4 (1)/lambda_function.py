import json
import boto3
import os
from datetime import datetime, timezone
from boto3.dynamodb.conditions import Key, Attr

dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
ses_client = boto3.client('ses', region_name='ap-south-1')
sns_client = boto3.client('sns', region_name='ap-south-1')

SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'no-reply@example.com')
SNS_TOPIC_ARN = os.environ.get('SNS_TOPIC_ARN', '')

def lambda_handler(event, context):
    try:
        students_table = dynamodb.Table('lms-students')
        progress_table = dynamodb.Table('lms-student-progress')
        
        # Scan all students
        students_response = students_table.scan()
        students = students_response.get('Items', [])
        
        reminders_sent = 0
        
        for student in students:
            student_id = student.get('student_id')
            student_email = student.get('email', '')
            student_name = student.get('name', 'Student')
            
            # Get student progress
            progress_response = progress_table.query(
                KeyConditionExpression=Key('student_id').eq(student_id)
            )
            progress_items = progress_response.get('Items', [])
            
            # Find incomplete modules
            incomplete = [p for p in progress_items if p.get('status') != 'completed']
            
            if incomplete:
                module_list = ', '.join([p.get('course_module_id', '') for p in incomplete[:3]])
                
                subject = f'Study Reminder - LMS Adaptive Learning'
                body = f'''
Hello {student_name},

This is a friendly reminder to continue your learning journey!

You have pending modules: {module_list}

Log in to the LMS portal to continue your progress.

Best regards,
LMS Adaptive Learning System
'''
                # Send email via SES
                if student_email and SENDER_EMAIL != 'no-reply@example.com':
                    try:
                        ses_client.send_email(
                            Source=SENDER_EMAIL,
                            Destination={'ToAddresses': [student_email]},
                            Message={
                                'Subject': {'Data': subject},
                                'Body': {'Text': {'Data': body}}
                            }
                        )
                        reminders_sent += 1
                    except Exception as email_err:
                        print(f'Email error for {student_email}: {str(email_err)}')
                
                # Send SNS notification
                if SNS_TOPIC_ARN:
                    try:
                        sns_client.publish(
                            TopicArn=SNS_TOPIC_ARN,
                            Message=f'Study reminder sent to {student_name} ({student_id}) for modules: {module_list}',
                            Subject='LMS Study Reminder'
                        )
                    except Exception as sns_err:
                        print(f'SNS error: {str(sns_err)}')
        
        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({
                'message': 'Study reminders processed',
                'students_processed': len(students),
                'reminders_sent': reminders_sent
            })
        }
    
    except Exception as e:
        print(f'Error: {str(e)}')
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': str(e)})
        }
