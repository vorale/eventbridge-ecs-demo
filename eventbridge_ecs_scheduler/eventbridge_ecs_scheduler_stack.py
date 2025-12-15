"""EventBridge ECS Scheduler Stack definition."""
from dataclasses import dataclass
from typing import Optional

from aws_cdk import Duration, RemovalPolicy, Stack
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ecs as ecs
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as events_targets
from aws_cdk import aws_logs as logs
from constructs import Construct


@dataclass
class StackConfig:
    """Configuration parameters for the EventBridge ECS Scheduler stack."""

    schedule_expression: str = "rate(1 minute)"
    task_cpu: int = 256
    task_memory: int = 512
    container_image: str = "demo"
    log_retention_days: int = 7


class EventBridgeEcsSchedulerStack(Stack):
    """CDK Stack for EventBridge scheduled ECS task execution."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: Optional[StackConfig] = None,
        **kwargs,
    ) -> None:
        """Initialize the EventBridge ECS Scheduler stack.

        Args:
            scope: CDK construct scope
            construct_id: Unique identifier for this stack
            config: Stack configuration parameters
            **kwargs: Additional stack arguments
        """
        super().__init__(scope, construct_id, **kwargs)

        self.config = config or StackConfig()

        # 2.1: VPC lookup and ECS Cluster
        self.vpc = ec2.Vpc.from_lookup(self, "DefaultVpc", is_default=True)
        self.cluster = ecs.Cluster(self, "EcsCluster", vpc=self.vpc)

        # 2.2: Fargate Task Definition with CloudWatch Logs
        self.task_log_group = logs.LogGroup(
            self,
            "TaskLogGroup",
            log_group_name="/ecs/scheduled-task",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        self.task_definition = ecs.FargateTaskDefinition(
            self,
            "TaskDefinition",
            cpu=self.config.task_cpu,
            memory_limit_mib=self.config.task_memory,
        )

        self.container = self.task_definition.add_container(
            "DemoContainer",
            image=ecs.ContainerImage.from_registry("amazon/amazon-ecs-sample"),
            logging=ecs.LogDrivers.aws_logs(
                stream_prefix="ecs-scheduled-task",
                log_group=self.task_log_group,
            ),
        )

        # 2.3: Security group for ECS tasks (allows outbound traffic)
        self.security_group = ec2.SecurityGroup(
            self,
            "TaskSecurityGroup",
            vpc=self.vpc,
            description="Security group for scheduled ECS tasks",
            allow_all_outbound=True,
        )

        # 2.4: EventBridge logging - dedicated CloudWatch Log Group
        self.eventbridge_log_group = logs.LogGroup(
            self,
            "EventBridgeLogGroup",
            log_group_name="/aws/events/ecs-scheduler",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # 2.3: EventBridge Rule with ECS target
        self.rule = events.Rule(
            self,
            "ScheduleRule",
            schedule=events.Schedule.expression(self.config.schedule_expression),
            description="Triggers ECS task every minute",
        )

        # Configure ECS target with public subnet placement and public IP
        self.rule.add_target(
            events_targets.EcsTask(
                cluster=self.cluster,
                task_definition=self.task_definition,
                task_count=1,
                subnet_selection=ec2.SubnetSelection(
                    subnet_type=ec2.SubnetType.PUBLIC
                ),
                security_groups=[self.security_group],
                assign_public_ip=True,
            )
        )

        # 2.4: Add CloudWatch Logs target to the same rule for logging
        self.rule.add_target(
            events_targets.CloudWatchLogGroup(self.eventbridge_log_group)
        )
