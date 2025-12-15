"""Property-based tests for EventBridge ECS Scheduler stack.

These tests verify universal properties that should hold across all valid configurations.
"""
import aws_cdk as cdk
from hypothesis import given, settings, strategies as st

from eventbridge_ecs_scheduler.eventbridge_ecs_scheduler_stack import (
    EventBridgeEcsSchedulerStack,
    StackConfig,
)


# Valid Fargate CPU/memory combinations
VALID_CPU_MEMORY = [
    (256, 512),
    (256, 1024),
    (256, 2048),
    (512, 1024),
    (512, 2048),
    (512, 3072),
    (512, 4096),
    (1024, 2048),
    (1024, 3072),
    (1024, 4096),
]

# Strategy for valid schedule expressions
schedule_strategy = st.sampled_from([
    "rate(1 minute)",
    "rate(5 minutes)",
    "rate(1 hour)",
    "rate(1 day)",
    "cron(0 12 * * ? *)",
    "cron(0 0 * * ? *)",
])

# Strategy for valid CPU/memory combinations
cpu_memory_strategy = st.sampled_from(VALID_CPU_MEMORY)


class TestStackSynthesisProperty:
    """
    **Feature: eventbridge-ecs-scheduler, Property 1: Stack synthesis produces valid CloudFormation**
    **Validates: Requirements 1.1**
    
    For any valid stack configuration (schedule expression, CPU, memory, container image),
    synthesizing the CDK stack SHALL produce a valid CloudFormation template containing
    all required resource types.
    """

    @given(
        schedule=schedule_strategy,
        cpu_memory=cpu_memory_strategy,
    )
    @settings(max_examples=100, deadline=None)
    def test_stack_synthesis_produces_valid_cloudformation(
        self, schedule: str, cpu_memory: tuple[int, int]
    ):
        """Property 1: Stack synthesis produces valid CloudFormation."""
        cpu, memory = cpu_memory
        config = StackConfig(
            schedule_expression=schedule,
            task_cpu=cpu,
            task_memory=memory,
        )

        app = cdk.App()
        stack = EventBridgeEcsSchedulerStack(
            app,
            "TestStack",
            config=config,
            env=cdk.Environment(account="123456789012", region="us-west-2"),
        )

        # Synthesize the stack
        template = app.synth().get_stack_by_name("TestStack").template

        # Verify required resource types exist
        resources = template.get("Resources", {})
        resource_types = {r.get("Type") for r in resources.values()}

        # Must contain ECS Cluster
        assert "AWS::ECS::Cluster" in resource_types, "Missing ECS Cluster"
        # Must contain Task Definition
        assert "AWS::ECS::TaskDefinition" in resource_types, "Missing Task Definition"
        # Must contain EventBridge Rule
        assert "AWS::Events::Rule" in resource_types, "Missing EventBridge Rule"
        # Must contain IAM Role (for task execution)
        assert "AWS::IAM::Role" in resource_types, "Missing IAM Role"
        # Must contain CloudWatch Log Group
        assert "AWS::Logs::LogGroup" in resource_types, "Missing Log Group"



class TestConfigurationPropagationProperty:
    """
    **Feature: eventbridge-ecs-scheduler, Property 2: Configuration parameters affect synthesized output**
    **Validates: Requirements 4.4**
    
    For any different schedule expression value provided to the stack,
    the synthesized CloudFormation template SHALL contain an EventBridge Rule
    with that exact schedule expression in its ScheduleExpression property.
    """

    @given(schedule=schedule_strategy)
    @settings(max_examples=100, deadline=None)
    def test_schedule_expression_propagates_to_template(self, schedule: str):
        """Property 2: Configuration parameters affect synthesized output."""
        config = StackConfig(schedule_expression=schedule)

        app = cdk.App()
        stack = EventBridgeEcsSchedulerStack(
            app,
            "TestStack",
            config=config,
            env=cdk.Environment(account="123456789012", region="us-west-2"),
        )

        # Synthesize the stack
        template = app.synth().get_stack_by_name("TestStack").template

        # Find EventBridge Rule resources and verify schedule expression
        resources = template.get("Resources", {})
        rule_found = False
        
        for resource in resources.values():
            if resource.get("Type") == "AWS::Events::Rule":
                props = resource.get("Properties", {})
                if "ScheduleExpression" in props:
                    assert props["ScheduleExpression"] == schedule, (
                        f"Expected schedule '{schedule}', got '{props['ScheduleExpression']}'"
                    )
                    rule_found = True

        assert rule_found, "No EventBridge Rule with ScheduleExpression found"
