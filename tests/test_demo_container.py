"""Unit tests for demo container application.

These tests verify the demo container script outputs correctly and exits properly.
"""
import re
import subprocess
import sys
from pathlib import Path


class TestDemoContainerScript:
    """Tests for demo container Python script."""

    def test_script_outputs_timestamped_message(self):
        """Verify script outputs a message with ISO timestamp format."""
        result = subprocess.run(
            [sys.executable, "demo_container/app.py"],
            capture_output=True,
            text=True,
        )
        
        # Check output contains ISO 8601 timestamp pattern
        iso_timestamp_pattern = r"\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
        assert re.search(iso_timestamp_pattern, result.stdout), (
            f"Expected ISO timestamp in output, got: {result.stdout}"
        )

    def test_script_exits_with_code_zero(self):
        """Verify script exits with status code 0."""
        result = subprocess.run(
            [sys.executable, "demo_container/app.py"],
            capture_output=True,
            text=True,
        )
        
        assert result.returncode == 0, (
            f"Expected exit code 0, got: {result.returncode}"
        )

    def test_script_output_contains_success_message(self):
        """Verify script output contains success indication."""
        result = subprocess.run(
            [sys.executable, "demo_container/app.py"],
            capture_output=True,
            text=True,
        )
        
        assert "successfully" in result.stdout.lower(), (
            f"Expected success message in output, got: {result.stdout}"
        )
