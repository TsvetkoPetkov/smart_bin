from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


SERVICE_NAME = "smart-bin.service"
STATUS_TIMEOUT_SECONDS = 5
ACTION_TIMEOUT_SECONDS = 15
ALLOWED_STATUSES = {"active", "inactive", "activating", "deactivating", "failed"}


@dataclass(frozen=True)
class ServiceResult:
    status: str
    success: bool
    message: str
    stdout: str = ""
    stderr: str = ""
    systemctl_path: str | None = None


def _normalize_status(value: str | None) -> str:
    normalized = (value or "").strip().lower()
    return normalized if normalized in ALLOWED_STATUSES else "unknown"


def _resolve_systemctl_path() -> str | None:
    return shutil.which("systemctl")


def _run_systemctl(
    *args: str,
    timeout_seconds: int,
) -> ServiceResult:
    systemctl_path = _resolve_systemctl_path()
    if not systemctl_path:
        return ServiceResult(
            status="unknown",
            success=False,
            message="systemctl is unavailable on this host.",
        )

    command = ["sudo", "-n", systemctl_path, *args]

    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except FileNotFoundError as error:
        return ServiceResult(
            status="unknown",
            success=False,
            message=f"Required command is unavailable: {error.filename}",
            systemctl_path=systemctl_path,
        )
    except subprocess.TimeoutExpired:
        return ServiceResult(
            status="unknown",
            success=False,
            message=f"systemctl command timed out after {timeout_seconds}s.",
            systemctl_path=systemctl_path,
        )

    stdout = completed.stdout.strip()
    stderr = completed.stderr.strip()

    if completed.returncode != 0:
        error_message = stderr or stdout or f"systemctl exited with code {completed.returncode}."
        return ServiceResult(
            status="unknown",
            success=False,
            message=error_message,
            stdout=stdout,
            stderr=stderr,
            systemctl_path=systemctl_path,
        )

    resolved_status = "unknown"
    if args and args[0] == "show":
        resolved_status = _normalize_status(stdout)
    elif args and args[0] == "is-active":
        resolved_status = _normalize_status(stdout)

    return ServiceResult(
        status=resolved_status,
        success=True,
        message="Command completed successfully.",
        stdout=stdout,
        stderr=stderr,
        systemctl_path=systemctl_path,
    )


def get_service_status() -> ServiceResult:
    result = _run_systemctl(
        "show",
        SERVICE_NAME,
        "--property",
        "ActiveState",
        "--value",
        timeout_seconds=STATUS_TIMEOUT_SECONDS,
    )
    if not result.success:
        return result

    return ServiceResult(
        status=_normalize_status(result.stdout),
        success=True,
        message="Service status retrieved successfully.",
        stdout=result.stdout,
        stderr=result.stderr,
        systemctl_path=result.systemctl_path,
    )


def start_service() -> ServiceResult:
    result = _run_systemctl(
        "start",
        SERVICE_NAME,
        timeout_seconds=ACTION_TIMEOUT_SECONDS,
    )
    if result.success:
        return ServiceResult(
            status="unknown",
            success=True,
            message="Start command completed successfully.",
            stdout=result.stdout,
            stderr=result.stderr,
            systemctl_path=result.systemctl_path,
        )
    return result


def stop_service() -> ServiceResult:
    result = _run_systemctl(
        "stop",
        SERVICE_NAME,
        timeout_seconds=ACTION_TIMEOUT_SECONDS,
    )
    if result.success:
        return ServiceResult(
            status="unknown",
            success=True,
            message="Stop command completed successfully.",
            stdout=result.stdout,
            stderr=result.stderr,
            systemctl_path=result.systemctl_path,
        )
    return result
