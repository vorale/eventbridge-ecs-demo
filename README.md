# EventBridge ECS Scheduler

A Python AWS CDK application that creates an EventBridge scheduled rule to trigger ECS Fargate tasks at regular intervals (every minute). This demonstrates infrastructure-as-code capabilities for serverless task scheduling using AWS managed services.

## Architecture

```
EventBridge Rule (rate: 1 minute)
        │
        ▼ RunTask API
    ECS Cluster (Fargate)
        │
        ▼
    ECS Task → CloudWatch Logs
```

The solution creates:
- ECS Cluster configured for Fargate launch type
- Fargate Task Definition with a demo container
- EventBridge Rule that triggers the task every minute
- CloudWatch Log Groups for task and EventBridge logging
- IAM roles with required permissions

## Prerequisites

Before deploying, ensure you have the following installed:

- **Python 3.13+**: [Download Python](https://www.python.org/downloads/)
- **AWS CLI**: [Install AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- **AWS CDK**: Install via npm: `npm install -g aws-cdk`
- **Docker**: [Install Docker](https://docs.docker.com/get-docker/) (for building custom container images)

### AWS Configuration

Configure your AWS credentials:

```bash
aws configure
```

Ensure your AWS account has permissions to create:
- ECS Clusters and Task Definitions
- EventBridge Rules
- IAM Roles and Policies
- CloudWatch Log Groups
- VPC resources (or access to default VPC)

## Environment Setup

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd eventbridge-ecs-scheduler
   ```

2. **Create and activate a virtual environment**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Install development dependencies** (for running tests)

   ```bash
   pip install -r requirements-dev.txt
   ```

## Deployment

### 1. Bootstrap CDK (first-time only)

If this is your first time using CDK in your AWS account/region, bootstrap the environment:

```bash
cdk bootstrap
```

### 2. Synthesize CloudFormation template

Generate the CloudFormation template to review the resources:

```bash
cdk synth
```

This outputs the CloudFormation template to `cdk.out/` directory.

### 3. Deploy the stack

Deploy to your AWS account:

```bash
cdk deploy
```

Review the changes and confirm deployment when prompted.

### Configuration Options

The stack accepts configurable parameters via `StackConfig`:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `schedule_expression` | `rate(1 minute)` | EventBridge schedule expression |
| `task_cpu` | `256` | Fargate CPU units (0.25 vCPU) |
| `task_memory` | `512` | Fargate memory in MiB |
| `container_image` | `demo` | Container image reference |
| `log_retention_days` | `7` | CloudWatch log retention |

To customize, modify `app.py`:

```python
config = StackConfig(
    schedule_expression="rate(5 minutes)",
    task_cpu=512,
    task_memory=1024,
)
```

## Verifying Deployment

### Check CloudWatch Logs

1. Open the [CloudWatch Console](https://console.aws.amazon.com/cloudwatch/)
2. Navigate to **Logs** → **Log groups**
3. Find the log group `/ecs/scheduled-task`
4. View log streams to see task execution output:
   ```
   [2024-01-15T10:30:00.123456+00:00] ECS Scheduled Task executed successfully!
   ```

### Check EventBridge Logs

1. In CloudWatch Logs, find `/aws/events/ecs-scheduler`
2. View EventBridge rule invocation logs

### Check ECS Console

1. Open the [ECS Console](https://console.aws.amazon.com/ecs/)
2. Navigate to **Clusters** → **EventBridgeEcsSchedulerStack-EcsCluster**
3. View **Tasks** tab to see running and stopped tasks

## Running Tests

Run the test suite:

```bash
pytest
```

Run with verbose output:

```bash
pytest -v
```

Run specific test files:

```bash
pytest tests/test_eventbridge_ecs_scheduler_stack.py
pytest tests/test_properties.py
pytest tests/test_demo_container.py
```

## Cleanup

To avoid ongoing charges, destroy the stack when done:

```bash
cdk destroy
```

Confirm deletion when prompted.

## Project Structure

```
eventbridge-ecs-scheduler/
├── app.py                          # CDK app entry point
├── eventbridge_ecs_scheduler/
│   ├── __init__.py
│   └── eventbridge_ecs_scheduler_stack.py  # Main stack definition
├── demo_container/
│   ├── Dockerfile                  # Demo container definition
│   └── app.py                      # Demo application script
├── tests/
│   ├── __init__.py
│   ├── test_eventbridge_ecs_scheduler_stack.py
│   ├── test_properties.py
│   └── test_demo_container.py
├── cdk.json                        # CDK configuration
├── requirements.txt                # Python dependencies
├── requirements-dev.txt            # Dev dependencies
└── README.md                       # This file
```

## Troubleshooting

### VPC Lookup Fails

If CDK synthesis fails with VPC lookup errors:
- Ensure AWS credentials are configured
- Verify the default VPC exists in your region
- Check that `CDK_DEFAULT_ACCOUNT` and `CDK_DEFAULT_REGION` are set

### Task Fails to Start

If ECS tasks fail:
- Check CloudWatch Logs for error messages
- Verify the container image is accessible
- Ensure the task has network connectivity (public IP assigned)

### EventBridge Rule Not Triggering

If tasks aren't being triggered:
- Verify the rule is enabled in EventBridge console
- Check EventBridge logs in `/aws/events/ecs-scheduler`
- Ensure IAM roles have correct permissions

## License

This project is provided as a demonstration of AWS CDK capabilities.
