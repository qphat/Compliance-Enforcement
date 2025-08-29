### Compliance Enforcement

This project provisions an AWS Config rule with automated remediation using SSM Automation and Lambda to enforce EC2 required tags. An optional Lambda/document is included for enforcing a default IAM instance profile.

## Project structure
- `deploy/cloudFormation.yaml`: CloudFormation for Config rule, remediation, and an embedded SSM Automation document for tagging.
- `document/EC2RequiedTag.yaml`: Source content for the tagging SSM document (mirrored in the template).
- `document/EC2RequiredInstanceProfile.yaml`: Source content for instance profile remediation (not yet embedded).
- `lambda/apply_required_tags.py`: Lambda to add `Environment=Prod` to an EC2 instance.
- `lambda/update_iam_profile.py`: Lambda to associate/replace an EC2 instance profile.

## Prerequisites
- AWS CLI v2 configured; permissions for CloudFormation, Config, SSM, Lambda.
- Region examples use `us-east-1`.
- AWS Config recorder and delivery channel enabled in the account.

## Update placeholders
- Replace `<account_id>` in SSM docs and in the embedded doc inside `cloudFormation.yaml`.
- Set `DEFAULT_PROFILE_ARN` in `lambda/update_iam_profile.py` to your default instance profile ARN.
- If needed, change required tag in `cloudFormation.yaml` under `InputParameters`:
  - `tag1Key: "Environment"`
  - `tag1Value: "Prod"`

## Deploy
```bash
aws cloudformation deploy \
  --stack-name compliance-enforcement \
  --template-file deploy/cloudFormation.yaml \
  --region us-east-1
```

## Verify
- In AWS Console → Config → Rules, locate `required-tags`.
- Ensure remediation targets the created SSM document.
- Evaluate an EC2 instance missing the tag; remediation should tag with `Environment=Prod`.

## Optional: Instance profile remediation
- Deploy the Lambda from `lambda/update_iam_profile.py` and set `DEFAULT_PROFILE_ARN`.
- To manage via CloudFormation, add another `AWS::SSM::Document` (use `document/EC2RequiredInstanceProfile.yaml`) and corresponding `AWS::Config::RemediationConfiguration`.

## Cleanup
```bash
aws cloudformation delete-stack --stack-name compliance-enforcement --region us-east-1
```
