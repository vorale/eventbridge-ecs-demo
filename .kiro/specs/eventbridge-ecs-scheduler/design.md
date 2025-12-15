# Design Document

## Overview

This design describes a Python AWS CDK application that creates an EventBridge scheduled rule to trigger ECS Fargate tasks every minute. The solution uses the default VPC for simplicity and includes a sample containerized application that logs timestamped messages to CloudWatch for demonstration purposes.

The architecture follows AWS best practices for serverless scheduled task execution, leveraging EventBridge's native ECS integration via the RunTask API.

## Architecture

```mermaid
flowchart LR
    subgraph AWS Cloud
        EB[EventBridge Rule<br/>rate: 1 minute]
        subgraph Default VPC
            ECS[ECS Cluster<br/>Fargate]
            Task[ECS Task]
        end
        CW[CloudWatch Logs]
        IAM[IAM Roles]
    end
    
    EB -->|RunTask API| ECS
    ECS --> Task
    Task -->|logs| CW
    IAM -.->|permissions| EB
    IAM -.->|execution role| Task
```

### Flow Description

1. EventBridge Rule triggers every minute based on schedule expression
2. EventBridge invokes ECS RunTask API with configured parameters
3. ECS Cluster launches a new Fargate task using the Task Definition
4. Task runs the demo container which outputs a timestamped log message
5. Container logs are sent to CloudWatch Logs via awslogs driver
6. Task exits with status 0 after completion

## Components and Interfaces

### CDK Stack Components

| Component | CDK Construct | Purpose |
|-----------|---------------|---------|
| VPC Lookup | `ec2.Vpc.from_lookup()` | Reference default VPC |
| ECS Cluster | `ecs.Cluster` | Container orchestration |
| Task Definition | `ecs.FargateTaskDefinition` | Container blueprint |
| Container Definition | `ecs.ContainerDefinition` | Container configuration |
| EventBridge Rule | `events.Rule` | Schedule trigger |
| ECS Target | `events_targets.EcsTask` | RunTask integration |
| Log Group | `logs.LogGroup` | Container log storage |
| EventBridge Log Group | `logs.LogGroup` | EventBridge rule execution logs |

### IAM Roles

| Role | Purpose | Key Permissions |
|------|---------|-----------------|
| Task Execution Role | Pull images, write logs | `ecr:GetAuthorizationToken`, `logs:CreateLogStream`, `logs:PutLogEvents` |
| Task Role | Application permissions | Minimal (demo has no AWS API calls) |
| EventBridge Role | Invoke ECS RunTask | `ecs:RunTask`, `iam:PassRole` |

### Project Structure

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
│   └── test_eventbridge_ecs_scheduler_stack.py
├── cdk.json                        # CDK configuration
├── requirements.txt                # Python dependencies
├── requirements-dev.txt            # Dev dependencies (pytest)
└── README.md                       # Documentation
```

## Data Models

### CDK Stack Configuration

```python
@dataclass
class StackConfig:
    """Configuration parameters for the EventBridge ECS Scheduler stack."""
    schedule_expression: str = "rate(1 minute)"  # EventBridge schedule
    task_cpu: int = 256                          # Fargate CPU units
    task_memory: int = 512                       # Fargate memory (MiB)
    container_image: str = "demo"                # Container image reference
    log_retention_days: int = 7                  # CloudWatch log retention
```

### Task Definition Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| CPU | 256 | 0.25 vCPU (minimum Fargate) |
| Memory | 512 MiB | Minimum for 256 CPU |
| Network Mode | awsvpc | Required for Fargate |
| Launch Type | FARGATE | Serverless execution |

### Network Configuration

| Parameter | Value | Description |
|-----------|-------|-------------|
| Subnets | Public subnets | Tasks run in public subnets of default VPC |
| Assign Public IP | ENABLED | Required for Fargate tasks in public subnets to pull images |
| Security Group | Auto-created | Allows outbound traffic for image pull and logging |

### EventBridge Rule Configuration

| Parameter | Value | Description |
|-----------|-------|-------------|
| Schedule | `rate(1 minute)` | Trigger frequency |
| Target | EcsTask | RunTask integration |
| Task Count | 1 | Tasks per invocation |

### EventBridge Logging Configuration

| Parameter | Value | Description |
|-----------|-------|-------------|
| Log Level | ALL | Full logging for all rule invocations |
| Log Group | `/aws/events/ecs-scheduler` | Dedicated log group for EventBridge |
| Metrics | Enabled | CloudWatch metrics for rule invocations |

EventBridge logging captures:
- Rule invocations (successful and failed)
- Target delivery status
- Error details for failed invocations



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Stack synthesis produces valid CloudFormation

*For any* valid stack configuration (schedule expression, CPU, memory, container image), synthesizing the CDK stack SHALL produce a valid CloudFormation template containing all required resource types (ECS Cluster, Task Definition, EventBridge Rule, IAM Roles, Log Group).

**Validates: Requirements 1.1**

### Property 2: Configuration parameters affect synthesized output

*For any* different schedule expression value provided to the stack, the synthesized CloudFormation template SHALL contain an EventBridge Rule with that exact schedule expression in its ScheduleExpression property.

**Validates: Requirements 4.4**

## Error Handling

| Scenario | Handling Strategy |
|----------|-------------------|
| Default VPC not found | CDK synthesis fails with clear error message indicating VPC lookup failure |
| Invalid schedule expression | CloudFormation deployment fails with EventBridge validation error |
| Container image not found | ECS task fails to start; visible in ECS console and CloudWatch |
| Insufficient IAM permissions | Task execution fails; error logged to CloudWatch |
| Network connectivity issues | Task fails to pull image; retry handled by ECS |

### CDK Synthesis Errors

- VPC lookup requires AWS credentials and region configuration
- Stack synthesis in test environment uses mock VPC context

### Runtime Errors

- ECS tasks that fail are visible in ECS console with failure reason
- CloudWatch Logs capture container stderr for debugging
- EventBridge maintains invocation metrics for monitoring

## Testing Strategy

### Testing Framework

- **Unit/Integration Tests**: pytest with aws-cdk-lib assertions
- **Property-Based Tests**: hypothesis library for Python

### Unit Tests (CDK Assertions)

Unit tests verify specific CloudFormation resources are created correctly:

1. **Resource Existence Tests**
   - Verify ECS Cluster resource exists
   - Verify Fargate Task Definition exists with correct CPU/memory
   - Verify EventBridge Rule exists with correct schedule
   - Verify IAM roles exist with required policies
   - Verify CloudWatch Log Group exists

2. **Resource Configuration Tests**
   - Verify Task Definition uses FARGATE compatibility
   - Verify Container Definition uses awslogs driver
   - Verify EventBridge target references correct cluster and task definition
   - Verify network configuration includes subnets and security groups

3. **Demo Container Tests**
   - Verify demo script outputs timestamped message
   - Verify demo script exits with code 0

### Property-Based Tests

Property-based tests verify universal properties across configurations:

1. **Stack Synthesis Property Test**
   - Generate random valid configurations (schedule expressions, CPU/memory combinations)
   - Verify synthesized template always contains required resource types
   - Uses hypothesis library for input generation

2. **Configuration Propagation Property Test**
   - Generate random schedule expressions
   - Verify the exact expression appears in synthesized EventBridge Rule

### Test File Structure

```
tests/
├── __init__.py
├── test_eventbridge_ecs_scheduler_stack.py  # Unit tests with CDK assertions
├── test_properties.py                        # Property-based tests
└── test_demo_container.py                    # Demo container tests
```

### Test Annotations

All property-based tests will be annotated with:
- `**Feature: eventbridge-ecs-scheduler, Property {number}: {property_text}**`
- `**Validates: Requirements X.Y**`

### Test Configuration

- Property-based tests configured for minimum 100 iterations
- CDK tests use synthesized template assertions
- Demo container tests run the Python script directly
