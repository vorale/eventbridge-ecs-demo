#!/usr/bin/env python3
"""CDK app entry point for EventBridge ECS Scheduler."""
import os

import aws_cdk as cdk

from eventbridge_ecs_scheduler.eventbridge_ecs_scheduler_stack import (
    EventBridgeEcsSchedulerStack,
    StackConfig,
)

app = cdk.App()

# Configure environment to use us-west-2 region and current AWS profile
env = cdk.Environment(
    account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
    region=os.environ.get("CDK_DEFAULT_REGION", "us-west-2"),
)

# Create stack with default configuration
config = StackConfig()

EventBridgeEcsSchedulerStack(
    app,
    "EventBridgeEcsSchedulerStack",
    config=config,
    env=env,
)

app.synth()
