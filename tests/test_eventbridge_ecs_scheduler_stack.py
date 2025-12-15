"""Unit tests for EventBridge ECS Scheduler CDK stack.

These tests verify specific CloudFormation resources are created correctly.
"""
import aws_cdk as cdk
from aws_cdk import assertions

from eventbridge_ecs_scheduler.eventbridge_ecs_scheduler_stack import (
    EventBridgeEcsSchedulerStack,
    StackConfig,
)


def create_test_stack(config: StackConfig = None) -> assertions.Template:
    """Create a test stack and return its template for assertions."""
    app = cdk.App()
    stack = EventBridgeEcsSchedulerStack(
        app,
        "TestStack",
        config=config or StackConfig(),
        env=cdk.Environment(account="123456789012", region="us-west-2"),
    )
    return assertions.Template.from_stack(stack)


class TestEcsCluster:
    """Tests for ECS Cluster resource."""

    def test_ecs_cluster_exists(self):
        """Verify ECS Cluster resource exists."""
        template = create_test_stack()
        template.resource_count_is("AWS::ECS::Cluster", 1)


class TestTaskDefinition:
    """Tests for Fargate Task Definition."""

    def test_task_definition_exists(self):
        """Verify Task Definition resource exists."""
        template = create_test_stack()
        template.resource_count_is("AWS::ECS::TaskDefinition", 1)

    def test_task_definition_has_correct_cpu(self):
        """Verify Task Definition has correct CPU configuration."""
        config = StackConfig(task_cpu=256)
        template = create_test_stack(config)
        template.has_resource_properties(
            "AWS::ECS::TaskDefinition",
            {"Cpu": "256"},
        )

    def test_task_definition_has_correct_memory(self):
        """Verify Task Definition has correct memory configuration."""
        config = StackConfig(task_memory=512)
        template = create_test_stack(config)
        template.has_resource_properties(
            "AWS::ECS::TaskDefinition",
            {"Memory": "512"},
        )


    def test_task_definition_uses_fargate(self):
        """Verify Task Definition uses Fargate compatibility."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::ECS::TaskDefinition",
            {"RequiresCompatibilities": ["FARGATE"]},
        )

    def test_task_definition_uses_awsvpc_network_mode(self):
        """Verify Task Definition uses awsvpc network mode."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::ECS::TaskDefinition",
            {"NetworkMode": "awsvpc"},
        )


class TestEventBridgeRule:
    """Tests for EventBridge Rule."""

    def test_eventbridge_rule_exists(self):
        """Verify EventBridge Rule resource exists."""
        template = create_test_stack()
        template.resource_count_is("AWS::Events::Rule", 1)  # Single rule with multiple targets

    def test_eventbridge_rule_has_correct_schedule(self):
        """Verify EventBridge Rule has correct schedule expression."""
        config = StackConfig(schedule_expression="rate(1 minute)")
        template = create_test_stack(config)
        template.has_resource_properties(
            "AWS::Events::Rule",
            {"ScheduleExpression": "rate(1 minute)"},
        )

    def test_eventbridge_rule_is_enabled(self):
        """Verify EventBridge Rule is enabled."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Events::Rule",
            {"State": "ENABLED"},
        )


class TestIamRoles:
    """Tests for IAM roles."""

    def test_iam_roles_exist(self):
        """Verify IAM roles are created."""
        template = create_test_stack()
        # At least task execution role and events role
        resources = template.find_resources("AWS::IAM::Role")
        assert len(resources) >= 2, "Expected at least 2 IAM roles"

    def test_task_execution_role_has_ecs_permissions(self):
        """Verify task execution role has ECS task execution policy."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::IAM::Role",
            {
                "AssumeRolePolicyDocument": {
                    "Statement": assertions.Match.array_with([
                        assertions.Match.object_like({
                            "Action": "sts:AssumeRole",
                            "Effect": "Allow",
                            "Principal": {"Service": "ecs-tasks.amazonaws.com"},
                        })
                    ])
                }
            },
        )


class TestCloudWatchLogGroups:
    """Tests for CloudWatch Log Groups."""

    def test_log_groups_exist(self):
        """Verify CloudWatch Log Groups are created."""
        template = create_test_stack()
        # Task log group + EventBridge log group
        template.resource_count_is("AWS::Logs::LogGroup", 2)

    def test_task_log_group_name(self):
        """Verify task log group has correct name."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Logs::LogGroup",
            {"LogGroupName": "/ecs/scheduled-task"},
        )

    def test_eventbridge_log_group_name(self):
        """Verify EventBridge log group has correct name."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::Logs::LogGroup",
            {"LogGroupName": "/aws/events/ecs-scheduler"},
        )


class TestNetworkConfiguration:
    """Tests for network configuration."""

    def test_security_group_exists(self):
        """Verify security group is created."""
        template = create_test_stack()
        template.resource_count_is("AWS::EC2::SecurityGroup", 1)

    def test_security_group_allows_outbound(self):
        """Verify security group allows outbound traffic."""
        template = create_test_stack()
        template.has_resource_properties(
            "AWS::EC2::SecurityGroup",
            {
                "SecurityGroupEgress": assertions.Match.array_with([
                    assertions.Match.object_like({
                        "CidrIp": "0.0.0.0/0",
                        "IpProtocol": "-1",
                    })
                ])
            },
        )
