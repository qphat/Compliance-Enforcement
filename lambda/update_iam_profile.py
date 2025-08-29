import json
import os
import boto3
from botocore.exceptions import ClientError
import logging

# It is a good practice to use proper logging.
# Here we are using the logging module of python.
# https://docs.python.org/3/library/logging.html

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Use the boto3 client for a more direct approach to API calls.
ec2_client = boto3.client('ec2')

# ⚠️ ACTION REQUIRED:
# Replace the placeholder with the ARN of your default IAM instance profile.
DEFAULT_PROFILE_ARN = 'arn:aws:iam::123456789012:instance-profile/your-default-profile-name'

def lambda_handler(event, context):
    logger.info(f"Received event: {json.dumps(event, indent=2)}")

    try:
        # The 'instanceId' is assumed to be in the event payload.
        # If this function is triggered by an AWS Config Rule, the ID is typically
        # located at event['detail']['resourceId'].
        instance_id = event['instanceId']

        # Get details of the specific EC2 instance to check its current profile.
        response = ec2_client.describe_instances(InstanceIds=[instance_id])
        instance_details = response['Reservations'][0]['Instances'][0]

        # Check for an existing IAM instance profile association.
        current_profile = instance_details.get('IamInstanceProfile')

        # Define the target profile for association.
        new_profile = {'Arn': DEFAULT_PROFILE_ARN}

        # Handle the association based on whether a profile already exists.
        if current_profile:
            # If a profile exists, check if it's already the default one.
            if current_profile['Arn'] == DEFAULT_PROFILE_ARN:
                logger.info(f"Instance '{instance_id}' is already compliant. No action needed.")
                annotation = f"Instance '{instance_id}' already has the correct default profile."
            else:
                # Disassociate the old profile first.
                association_id = current_profile['AssociationId']
                logger.info(f"Disassociating existing profile '{current_profile['Arn']}' from instance '{instance_id}'.")
                ec2_client.disassociate_iam_instance_profile(AssociationId=association_id)

                # Associate the new default profile.
                logger.info(f"Associating default profile '{DEFAULT_PROFILE_ARN}' with instance '{instance_id}'.")
                ec2_client.associate_iam_instance_profile(
                    InstanceId=instance_id,
                    IamInstanceProfile=new_profile
                )
                annotation = f"Replaced existing IAM profile on instance '{instance_id}' with the default profile."
        else:
            # If no profile exists, simply associate the default one.
            logger.info(f"No existing IAM profile found on instance '{instance_id}'. Associating the default profile.")
            ec2_client.associate_iam_instance_profile(
                InstanceId=instance_id,
                IamInstanceProfile=new_profile
            )
            annotation = f"Associated the default IAM profile on instance '{instance_id}'."

        # The resource is now in a compliant state.
        return {
            "compliance_type": "COMPLIANT",
            "annotation": annotation
        }

    except ClientError as e:
        # Catch specific AWS API errors and provide a descriptive failure message.
        logger.error(f"AWS API Error: {e}")
        return {
            "compliance_type": "NON_COMPLIANT",
            "annotation": f"Failed to modify the instance profile due to an AWS API error: {e}"
        }
    except KeyError:
        # Handle cases where the event payload is missing the expected key.
        logger.error("Event payload is missing the 'instanceId' key.")
        return {
            "compliance_type": "NON_COMPLIANT",
            "annotation": "The 'instanceId' key was not found in the event payload."
        }
    except Exception as e:
        # Catch any other unexpected errors.
        logger.exception("An unexpected error occurred.")
        return {
            "compliance_type": "NON_COMPLIANT",
            "annotation": f"An unexpected error occurred: {e}"
        }