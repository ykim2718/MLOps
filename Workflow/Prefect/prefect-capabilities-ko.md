# Prefect Capabilities
Version 6 | Created: 2026-12-13 | Updated: 2026-12-13 13:11 UTC

- [1. Purpose](#1-purpose)
- [2. Summary](#2-summary)
- [3. Capability Taxonomy](#3-capability-taxonomy)
- [4. Application](#4-application)
- [5. Implementation](#5-implementation)
    - [5.1 Code Example](#51-code-example)
- [Appendix A. Terminology](#appendix-a-terminology)
- [Appendix B. Prefect Term](#appendix-b-prefect-term)
- [Appendix C. Windows Update Reboot](#appendix-c-windows-update-reboot)

## 1. Purpose

**Problem Statement**:<br>
Prefect 를 scheduler 기능으로만 알고, AI Agent 나 Orchestrator 를 위한 기능은 모른다.

**Goal**:

1. Prefect 의 기능을 분류한다.
2. 분류별로 응용 예를 정리한다.
3. AI Agent 나 Orchestrator 의 구현 방법을 제시한다.

**Non-Goal**:

- Prefect stack 의 설치와 구성은 다루지 않는다.
- Prefect CLI 와 `@task` 의 쓰임은 다루지 않는다.

## 2. Summary

1. Prefect 의 기능은 AI Agent 와 Orchestrator 관점에서 Workflow Orchestration 부터 Observability 까지 8 개로 나뉜다.
2. Prefect 의 응용 분야는 AI Agent Orchestration, MLOps, AIOps 를 비롯한 8 개이다.
3. AI Agent 가 수행할 작업을 판단하고, Prefect 는 그 작업의 실행 시점, 실행 위치, 순서, 조건, 실패 시 복구를 관리한다.
    - Windows Update 재부팅 design 에서 AI Agent 는 재부팅 여부만 정하고, 나머지 단계는 Prefect 의 8 기능이 하나씩 맡는다.

## 3. Capability Taxonomy

Prefect 는 단순한 scheduler 보다 Python 기반의 Workflow Orchestration Platform 으로 분류하는 것이 정확하며, 그 기능은 AI Agent 와 Orchestrator 관점에서 아래 8 개로 나뉜다.

Table 1. Prefect capabilities

| No.   | Capability              | Role                        |
| :---: | :---------------------: | :-------------------------: |
| 1     | Workflow Orchestration  | 작업 순서와 의존성 관리     |
| 2     | Scheduling              | 시간 기반 실행              |
| 3     | Event-driven Automation | 이벤트와 조건 기반 실행     |
| 4     | Execution Management    | 실행 환경과 자원 관리       |
| 5     | State Management        | 작업 진행 상태 관리         |
| 6     | Failure Recovery        | 오류 대응과 재실행          |
| 7     | Human-in-the-Loop       | 사람의 승인과 개입          |
| 8     | Observability           | 실행 이력, 로그, monitoring |

## 4. Application

Prefect 의 대표적인 응용 분야는 아래 8 개이다.

Table 2. Prefect application areas

| #     | Application Area            | Typical Use                        |
| :---: | :-------------------------: | :--------------------------------: |
| 1     | AI Agent Orchestration      | Multi-Agent 실행과 협업 관리       |
| 2     | MLOps                       | 모델 학습, 검증, 배포, 재학습      |
| 3     | AIOps                       | 시스템 이상 감지와 자동 복구       |
| 4     | IT Operations               | Windows Update, Reboot, Backup     |
| 5     | Data Engineering            | 데이터 수집, 전처리, ETL           |
| 6     | Distributed Computing       | 여러 PC 와 GPU server 의 작업 분배 |
| 7     | Business Process Automation | 업무 자동화와 승인 관리            |
| 8     | Self-healing Systems        | 장애 감지, 대응, 복구, 검증        |

## 5. Implementation

AI Agent 가 무엇을 수행할지 판단하면, Prefect 는 그 작업을 언제, 어디서, 어떤 순서로, 어떤 조건에서 실행하고 실패 시 어떻게 복구할지를 관리한다. 이 역할 분담을 [Appendix C](#appendix-c-windows-update-reboot) 의 Windows Update 재부팅에 적용한 design 은 아래 Fig 1 이다.

```text
Deployment "windows-reboot"    schedule: cron "0 4 * * 0"
        |
        v
Flow run on a worker of the work pool
    step 1  detect reboot need   Windows Update API, PowerShell
    step 2  AI Agent decision    reboot or skip
    step 3  human approval       pause_flow_run(wait_for_input=bool)
    step 4  reboot               shutdown.exe /r /t 60 over SSH
    step 5  health check         Remote Health Check, task retries
    step 6  emit event           emit_event("reboot.completed")
        |
        v
Deployment "post-reboot"       trigger: DeploymentEventTrigger on "reboot.completed"
    step 1  restore jobs         Windows Service, Task Scheduler
```

Fig 1. AI Agent and Orchestrator design for a Windows Update reboot

- AI Agent 는 step 2 에서 재부팅할지 건너뛸지만 정한다. 건너뛰면 flow run 은 step 3 부터 실행하지 않고 끝난다.
- Orchestrator 인 Prefect 는 나머지 step 의 순서, 실행 시점, 실행 위치, 승인 대기, 재시도, 다음 Deployment 실행을 맡는다.

Fig 1 의 각 step 이 쓰는 Prefect 기능을 Table 1 의 8 기능에 맞추면 아래 Table 3 이다.

Table 3. Prefect features used in the design

| #     | Capability              | Design Step               | Prefect Feature                        |
| :---: | :---------------------: | :-----------------------: | :------------------------------------: |
| 1     | Workflow Orchestration  | step 1 부터 6 까지의 순서 | `@flow`, `@task`                       |
| 2     | Scheduling              | 일요일 오전 4시 실행      | Deployment 의 cron `0 4 * * 0`         |
| 3     | Event-driven Automation | 재부팅 뒤 복구 실행       | `emit_event`, `DeploymentEventTrigger` |
| 4     | Execution Management    | 원격 PC 에서 실행         | work pool, worker                      |
| 5     | State Management        | step 별 진행 상태         | flow run state                         |
| 6     | Failure Recovery        | health check 재시도       | `retries`, `retry_delay_seconds`       |
| 7     | Human-in-the-Loop       | 재부팅 승인               | `pause_flow_run(wait_for_input=...)`   |
| 8     | Observability           | 실행 이력과 log           | Prefect UI 의 flow run 이력            |

### 5.1 Code Example

Fig 1 을 Prefect 3.9.8 로 구현한 code 는 아래이다.

```python
__author__ = 'yRocket'
__version__ = "0.0.0+20261213"  # Semantic Versioning: Major.Minor.Patch+YYYYMMDD

import subprocess
from datetime import datetime, timezone
from typing import Final, Literal, TypeAlias, get_args

import httpx
from prefect import flow, task, pause_flow_run, get_run_logger
from prefect.events import emit_event, DeploymentEventTrigger
from prefect.variables import Variable

__all__ = ["windows_reboot", "post_reboot"]

Decision: TypeAlias = Literal["reboot", "skip"]
DECISIONS: Final[tuple[Decision, ...]] = get_args(Decision)
REBOOT_FLAG: Final[str] = r"HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"
AGENT_URL_VARIABLE: Final[str] = "reboot_agent_url"  # Prefect Variable that holds the AI Agent endpoint
REBOOT_EVENT: Final[str] = "reboot.completed"
APPROVAL_TIMEOUT_SECONDS: Final[int] = 3600


def run_ssh(host: str, command: str) -> str:
    """Run a command on a Windows host over SSH and return its stdout; raise on a non-zero exit."""
    done = subprocess.run(["ssh", host, command], capture_output=True, text=True, check=True)
    return done.stdout.strip()


@task
def detect_reboot_need(host: str) -> bool:  # step 1
    out = run_ssh(host=host, command=f"powershell -Command \"Test-Path '{REBOOT_FLAG}'\"")
    if out not in ("True", "False"):
        raise ValueError(f"unexpected Test-Path output from {host}: {out!r}")
    return out == "True"


@task(retries=2, retry_delay_seconds=30)
def ask_agent(host: str) -> Decision:  # step 2
    url = Variable.get(AGENT_URL_VARIABLE)
    if not url:
        raise ValueError(f"Prefect Variable {AGENT_URL_VARIABLE!r} is not set")
    response = httpx.post(url, json={"host": host}, timeout=60)
    response.raise_for_status()
    decision = response.json().get("decision")
    if decision not in DECISIONS:
        raise ValueError(f"AI Agent returned {decision!r}; expected one of {DECISIONS}")
    return decision


@task
def reboot(host: str) -> datetime:  # step 4
    requested_at = datetime.now(timezone.utc)
    run_ssh(host=host, command="shutdown.exe /r /t 60")
    return requested_at


@task(retries=10, retry_delay_seconds=60)
def health_check(host: str, requested_at: datetime) -> None:  # step 5
    boot = run_ssh(host=host, command="powershell -Command \"(Get-CimInstance Win32_OperatingSystem)"
                                      ".LastBootUpTime.ToUniversalTime().ToString('o')\"")
    if datetime.fromisoformat(boot) <= requested_at:
        raise RuntimeError(f"{host} has not rebooted yet; last boot {boot}")


@flow
def windows_reboot(host: str) -> None:
    logger = get_run_logger()
    if not detect_reboot_need(host=host):
        logger.info(f"{host}: no reboot required")
        return
    if ask_agent(host=host) == "skip":
        logger.info(f"{host}: AI Agent chose skip")
        return
    approved = pause_flow_run(wait_for_input=bool, timeout=APPROVAL_TIMEOUT_SECONDS)  # step 3
    if not approved:
        logger.warning(f"{host}: reboot rejected by the operator")
        return
    requested_at = reboot(host=host)
    health_check(host=host, requested_at=requested_at)
    emit_event(event=REBOOT_EVENT, resource={"prefect.resource.id": f"windows.host.{host}"},
               payload={"host": host})  # step 6


@flow
def post_reboot(host: str, scheduled_task: str) -> None:  # post-reboot step 1
    run_ssh(host=host, command=f"schtasks /Run /TN \"{scheduled_task}\"")


if __name__ == '__main__':
    SOURCE = "https://github.com/<OWNER>/<REPO>.git"
    flow.from_source(source=SOURCE, entrypoint="windows_reboot.py:windows_reboot").deploy(
        name="windows-reboot", work_pool_name="<WORK_POOL>", cron="0 4 * * 0", parameters={"host": "<HOST>"})
    flow.from_source(source=SOURCE, entrypoint="windows_reboot.py:post_reboot").deploy(
        name="post-reboot", work_pool_name="<WORK_POOL>",
        triggers=[DeploymentEventTrigger(expect={REBOOT_EVENT}, match={"prefect.resource.id": "windows.host.*"},
                                         parameters={"host": "{{ event.payload.host }}",
                                                     "scheduled_task": "<TASK_NAME>"})])
```

Fig 1 의 각 step 에 code 가 적용되는 방법은 아래 Table 4 이다.

Table 4. Code applied to each step of Fig 1

| Step               | Code                                       | How                                                                                                        |
| :----------------: | :----------------------------------------: | :--------------------------------------------------------------------------------------------------------: |
| schedule           | `deploy(cron="0 4 * * 0")`                 | Deployment "windows-reboot" 를 일요일 오전 4시에 실행                                                      |
| step 1             | `detect_reboot_need`                       | SSH 로 PowerShell `Test-Path` 를 실행해 `RebootRequired` registry key 가 있는지 확인                       |
| step 2             | `ask_agent`                                | Prefect Variable `reboot_agent_url` 의 AI Agent endpoint 에 host 를 보내 `reboot` 또는 `skip` 을 받음      |
| step 3             | `pause_flow_run(wait_for_input=bool)`      | flow run 을 멈추고 운영자가 Prefect UI 에서 넣은 승인 값을 받음, 3600 초 안에 답이 없으면 flow run 실패    |
| step 4             | `reboot`                                   | SSH 로 `shutdown.exe /r /t 60` 을 실행하고 요청 시각을 돌려줌                                              |
| step 5             | `health_check`                             | `LastBootUpTime` 이 요청 시각보다 늦어질 때까지 60 초 간격으로 최대 10 번 재시도                           |
| step 6             | `emit_event`                               | `reboot.completed` event 에 host 를 payload 로 담아 보냄                                                   |
| post-reboot step 1 | `post_reboot`,<br>`DeploymentEventTrigger` | event 의 `payload.host` 로 Deployment "post-reboot" 를 실행하고 `schtasks /Run` 으로 예약 작업을 다시 시작 |

- `if __name__ == '__main__':` 아래의 두 `deploy` 호출이 Deployment 두 개를 Prefect server 에 등록한다. `<OWNER>`, `<REPO>`, `<WORK_POOL>`, `<HOST>`, `<TASK_NAME>` 은 실제 값으로 바꾼다.
- AI Agent 는 `reboot_agent_url` 이 가리키는 HTTP endpoint 이며, `{"host": ...}` 를 받아 `{"decision": "reboot"}` 또는 `{"decision": "skip"}` 을 돌려준다.

---

## Appendix A. Terminology

- **Deployment**: Flow 의 실행 환경과 실행 설정을 묶어 등록한 것.
- **Flow**: 수행할 작업의 코드.
- **Flow Run**: Deployment 가 한 번 실행되어 생긴 작업 instance.
- **Human-in-the-Loop**: 실행 도중 사람의 승인이나 개입을 받는 기능.
- **Orchestrator**: 여러 작업의 실행 순서, 조건, 실패 시 복구를 관리하는 system.
- **Schedule**: Deployment 를 언제 실행할지 정한 규칙.
- **work pool**: flow run 이 대기하는 queue 이자 실행 방식의 정의.
- **worker**: work pool 을 polling 하다가 flow run 을 가져가 실행하는 process.

## Appendix B. Prefect Term

Prefect 는 반복 실행을 Flow, Deployment, Schedule, Flow Run 네 용어로 나눈다.<br>
예를 들어 매일 오전 6시 실행에서 Flow 는 수행할 작업의 코드, Deployment 는 그 Flow 의 실행 환경과 실행 설정, Schedule 은 매일 오전 6시라는 실행 규칙이다. Flow Run 은 Schedule 이 정한 시각마다 Deployment 가 실행되어 생기는 작업 instance 이다.

매일 오전 6시에 실행하려면 Deployment 하나를 등록하고, 그 Deployment 가 주 7 번 실행된다. 7 개의 작업을 따로 등록하지 않는다.

Table 5. Objects for a daily 06:00 run

| Term       | Meaning                      | Count | Storage                                |
| :--------: | :--------------------------: | :---: | :------------------------------------: |
| Flow       | 수행할 작업의 코드           | 1     | Git 저장소의 코드 file                 |
| Deployment | 작업의 실행 환경과 실행 설정 | 1     | Prefect server DB                      |
| Schedule   | 매일 오전 6시 실행 규칙      | 1     | Prefect server DB 의 Deployment record |
| Flow Run   | 실제 실행되는 작업 instance  | 주 7  | Prefect server DB                      |

Prefect server DB 는 Prefect server 가 기동할 때 환경 변수 `PREFECT_SERVER_DATABASE_CONNECTION_URL` 이 가리키는 DB 이다. 예를 들어 이 값을 `postgresql+asyncpg://<USER>:<PASSWORD>@<POSTGRESQL_IP>:5432/prefect` 로 두면, Deployment, Schedule, Flow Run 은 PostgreSQL 의 `prefect` DB 에 저장된다.

## Appendix C. Windows Update Reboot

Windows Update 뒤 재부팅이 필요한 원격 PC 를 일요일 오전 4시에 재부팅하고 확인하는 기능과 그 구현 기술은 아래이다.

Table 6. Implementation technologies for a Windows Update reboot

| Function              | Implementation                  |
| :-------------------: | :-----------------------------: |
| 재부팅 필요 여부 감지 | Windows Update API, PowerShell  |
| 이벤트 전달           | Prefect Custom Event            |
| 일요일 오전 4시 지정  | Cron `0 4 * * 0`                |
| 실행 조건 확인        | Python, PowerShell              |
| 원격 PC 제어          | Prefect Worker, SSH             |
| 재부팅 명령           | `shutdown.exe /r /t 60`         |
| 재부팅 후 확인        | Remote Health Check             |
| 작업 자동 복구        | Windows Service, Task Scheduler |
