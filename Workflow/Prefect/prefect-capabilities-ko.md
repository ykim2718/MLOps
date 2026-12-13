# Prefect Capabilities
Version 8 | Created: 2026-12-13 | Updated: 2026-12-13 14:18 UTC

- [1. Purpose](#1-purpose)
- [2. Summary](#2-summary)
- [3. Capability Taxonomy](#3-capability-taxonomy)
- [4. Application](#4-application)
- [5. Implementation](#5-implementation)
- [Appendix A. Terminology](#appendix-a-terminology)
- [Appendix B. Prefect Term](#appendix-b-prefect-term)
- [Appendix C. Code Example](#appendix-c-code-example)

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

1. Prefect 의 기능은 이 문서의 분류로 Trigger Management 부터 Observability 까지 6 개로 나뉜다.
2. Prefect 의 응용 분야는 AI Agent Systems, MLOps, AIOps & IT Operations 를 비롯한 5 개이다.
3. AI Agent 가 수행할 작업을 판단하고, Prefect 는 그 작업의 실행 시점, 실행 위치, 순서, 조건, 실패 시 복구를 관리한다.
    - Windows Update 재부팅 design 에서 AI Agent 는 재부팅 여부만 정하고, 나머지 단계는 Prefect 의 6 기능이 나누어 맡는다.

## 3. Capability Taxonomy

Prefect 는 단순한 scheduler 보다 Python 기반의 Workflow Orchestration Platform 으로 분류하는 것이 정확하며, 그 기능은 AI Agent 와 Orchestrator 관점에서 아래 6 개로 나뉜다.

Table 1. Prefect capabilities

| #     | Capability                     | Question                               | Prefect Feature                                                                               | AI Agent Use                                                |
| :---: | :----------------------------: | :------------------------------------: | :-------------------------------------------------------------------------------------------: | :---------------------------------------------------------: |
| 1     | Trigger Management             | 언제, 무엇이 실행을 시작하는가         | `Cron`,<br>`DeploymentEventTrigger`,<br>`posture="Proactive"`,<br>`run_deployment`            | event 를 받아 agent 실행, 기대한 event 가 오지 않을 때 실행 |
| 2     | Workflow Control               | 어떤 순서와 조건으로 실행하는가        | `@flow`,<br>`@task`,<br>`wait_for`,<br>`pause_flow_run`,<br>`suspend_flow_run`                | agent 판단에 따른 분기, Human-in-the-Loop 승인 대기         |
| 3     | Execution Management           | 어디서, 몇 개를 동시에 실행하는가      | work pool,<br>worker,<br>`.submit`,<br>`.map`,<br>`.delay`,<br>`concurrency`,<br>`rate_limit` | 여러 agent 의 병렬 실행, LLM API 호출 수 제한               |
| 4     | State & Reliability Management | 실패하면 어떻게 다시 하거나 되돌리는가 | `retries`,<br>`cache_policy`,<br>`persist_result`,<br>`transaction`,<br>`on_rollback`         | 실패한 tool 호출 재시도, 같은 입력의 LLM 결과 재사용        |
| 5     | Configuration & Integration    | 설정과 외부 system 을 어떻게 잇는가    | `Variable`,<br>`Secret`,<br>`emit_event`,<br>`get_client`                                     | endpoint 와 API key 관리, 외부 system 의 agent 실행 요청    |
| 6     | Observability                  | 무엇이 어떻게 실행되었는가             | flow run state,<br>task run state,<br>`get_run_logger`,<br>`create_markdown_artifact`         | agent 의 판단 근거와 결과 기록                              |

- 6 분류는 이 문서가 Prefect 의 기능을 Question 열의 질문에 따라 묶은 것이며, Prefect 공식 문서에는 이 분류가 없다.
- Flow run state 와 task run state 는 따로 기록된다. Flow run 이 `Running` 인 동안 그 안의 task run 은 각자 `Retrying`, `Failed`, `Completed` 로 바뀐다.
- 여러 host 로 나누어 실행하는 분산 실행은 integration package `prefect-dask` 의 `DaskTaskRunner` 와 `prefect-ray` 의 `RayTaskRunner` 가 맡는다.
- 실행 중인 flow run 은 Prefect UI 나 API 로 취소할 수 있으며, 취소된 flow run 의 state 는 `Cancelled` 이다.

## 4. Application

Prefect 의 대표적인 응용 분야는 아래 5 개이다.

Table 2. Prefect application areas

| #     | Application Area            | Typical Use                                          |
| :---: | :-------------------------: | :--------------------------------------------------: |
| 1     | AI Agent Systems            | multi-agent 실행, tool 호출 재시도, 사람의 승인      |
| 2     | MLOps                       | model 학습, 검증, 배포, 재학습                       |
| 3     | AIOps & IT Operations       | 이상 감지와 자동 복구, Windows Update 재부팅, backup |
| 4     | Data Engineering            | data 수집, 전처리, ETL                               |
| 5     | Business Process Automation | 업무 자동화와 승인 관리                              |

## 5. Implementation

AI Agent 가 무엇을 수행할지 판단하면, Prefect 는 그 작업을 언제, 어디서, 어떤 순서로, 어떤 조건에서 실행하고 실패 시 어떻게 복구할지를 관리한다. 이 역할 분담을 Windows Update 재부팅에 적용한다.

Windows Update 뒤 재부팅이 필요한 원격 PC 를 America/Chicago 시간으로 일요일 오전 4시에 재부팅하고 확인하는 기능과 그 구현 기술은 아래 Table 3 이다.

Table 3. Implementation technologies for a Windows Update reboot

| Function                          | Implementation                                         |
| :-------------------------------: | :----------------------------------------------------: |
| 재부팅 필요 여부와 host 상태 수집 | PowerShell, `RebootRequired` registry key, CIM         |
| 이벤트 전달                       | Prefect Custom Event                                   |
| 일요일 오전 4시 지정              | 03:00 Cron `0 3 * * 0` 검토와 04:00 예약 실행          |
| 실행 조건 확인                    | AI Agent 판단, 운영자 승인                             |
| 원격 PC 제어                      | 관리 server 의 Prefect Worker, SSH                     |
| 중복 재부팅 방지                  | Deployment concurrency limit, idempotency key          |
| 재부팅 명령                       | `shutdown.exe /r /t 60`                                |
| 재부팅 후 확인                    | boot 시각, `RebootRequired` registry key, service 상태 |
| 작업 재시작                       | Task Scheduler `schtasks /Run`                         |

Table 3 의 기능을 Prefect 로 묶은 design 은 아래 Fig 1 이다.

```text
Deployment "reboot-review"     schedule: Cron "0 3 * * 0", timezone America/Chicago
        |
        v
Flow run on a worker of the management server
    step 1  collect host status   RebootRequired, CPU load, running tasks
    step 2  AI Agent decision     reboot or skip
    step 3  human approval        pause_flow_run(wait_for_input=bool) until 03:55
    step 4  schedule reboot       run_deployment(scheduled_time=04:00, idempotency_key)
        |
        v
Deployment "windows-reboot"    concurrency_limit: 1
    step 5  re-check and reboot   shutdown.exe /r /t 60 over SSH
    step 6  health check          boot time, RebootRequired, services, task retries
    step 7  emit event            emit_event("reboot.completed")
        |
        v
Deployment "restart-jobs"      trigger: DeploymentEventTrigger on "reboot.completed"
    step 8  restart jobs          schtasks /Run
```

Fig 1. AI Agent and Orchestrator design for a Windows Update reboot

- AI Agent 는 step 2 에서 host 상태를 보고 재부팅할지 건너뛸지만 정한다. 건너뛰거나 03:55 까지 승인이 없으면 step 4 부터 실행하지 않는다.
- Orchestrator 인 Prefect 는 나머지 step 의 순서, 실행 시점, 실행 위치, 승인 대기, 재시도, 다음 Deployment 실행을 맡는다.
- Worker 는 재부팅 대상이 아닌 관리 server 에서 실행한다. 대상 PC 에서 실행하면 step 5 의 재부팅으로 worker 가 멈춰 step 6 부터 실행되지 않는다.
- 대상 PC 에는 Windows Update 가 04:00 전에 스스로 재부팅하지 않도록 Group Policy `No auto-restart with logged on users for scheduled automatic updates installations` 를 켜 둔다.

Fig 1 의 각 step 이 쓰는 Prefect 기능을 Table 1 의 6 기능에 맞추면 아래 Table 4 이다.

Table 4. Prefect features used in the design

| #     | Capability                     | Design Step                                  | Prefect Feature                                                    |
| :---: | :----------------------------: | :------------------------------------------: | :----------------------------------------------------------------: |
| 1     | Trigger Management             | 03:00 검토, 04:00 재부팅, 재부팅 뒤 재시작   | `Cron`,<br>`run_deployment`,<br>`DeploymentEventTrigger`           |
| 2     | Workflow Control               | step 1 부터 8 까지의 순서, 승인 대기         | `@flow`,<br>`@task`,<br>`pause_flow_run`                           |
| 3     | Execution Management           | 관리 server 에서 실행, 중복 재부팅 방지      | work pool,<br>worker,<br>`concurrency_limit`,<br>`idempotency_key` |
| 4     | State & Reliability Management | health check 재시도                          | `retries`,<br>`retry_delay_seconds`                                |
| 5     | Configuration & Integration    | AI Agent endpoint 와 token, 재부팅 완료 알림 | `Variable`,<br>`Secret`,<br>`emit_event`                           |
| 6     | Observability                  | flow run 과 task run 의 이력과 log           | flow run state,<br>task run state,<br>`get_run_logger`             |

Fig 1 을 구현한 code 와 step 별 적용은 [Appendix C](#appendix-c-code-example) 에 있다.

---

## Appendix A. Terminology

- **Automation**: trigger 조건과 action 을 묶어, event 나 상태 변화가 있을 때 실행을 시작하는 규칙.
- **Block**: `Secret` 처럼 외부 system 의 설정과 인증 정보를 저장하는 객체.
- **Deployment**: Flow 의 실행 위치, 실행 설정, trigger 를 묶어 Prefect server 에 등록한 것.
- **Flow**: 수행할 작업을 Python 함수로 적은 코드.
- **Flow Run**: Flow 를 한 번 실행해 생긴 instance. Deployment 없이 Flow 함수를 직접 호출해도 생긴다.
- **Human-in-the-Loop**: 실행 도중 사람의 승인이나 개입을 받는 기능.
- **idempotency key**: 같은 key 로 두 번 요청해도 Flow Run 을 하나만 만들게 하는 값.
- **Orchestrator**: 여러 작업의 실행 순서, 조건, 실패 시 복구를 관리하는 system.
- **Result**: Task Run 이나 Flow Run 이 돌려준 값을 저장한 것.
- **Schedule**: Deployment 를 언제 실행할지 정한 규칙.
- **Task**: Flow 안에서 재시도, cache, 병렬 실행의 단위가 되는 Python 함수.
- **Task Run**: Task 를 한 번 실행해 생긴 instance.
- **Variable**: 이름으로 읽는 설정 값. 민감하지 않은 값만 둔다.
- **work pool**: 실행 infrastructure 의 종류와 설정을 정하고, flow run 을 worker 에 전달하는 단위.
- **work queue**: work pool 안에서 flow run 의 우선순위와 동시 실행 수를 나누는 queue.
- **worker**: work pool 을 polling 하다가 flow run 을 가져가 실행하는 process.

## Appendix B. Prefect Term

Prefect 는 반복 실행을 Flow, Deployment, Schedule, Flow Run 네 용어로 나눈다.<br>
예를 들어 매일 오전 6시 실행에서 Flow 는 수행할 작업의 코드, Deployment 는 그 Flow 의 실행 환경과 실행 설정, Schedule 은 매일 오전 6시라는 실행 규칙이다. Flow Run 은 Schedule 이 정한 시각마다 Deployment 가 실행되어 생기는 작업 instance 이다.

매일 오전 6시에 실행하려면 Deployment 하나를 등록하고, 그 Deployment 를 기반으로 주 7 개 Flow Run 이 예약된다. 7 개의 작업을 따로 등록하지 않는다.

Table 5. Objects for a daily 06:00 run

| Term       | Meaning                      | Count | Storage                                                                            |
| :--------: | :--------------------------: | :---: | :--------------------------------------------------------------------------------: |
| Flow       | 수행할 작업의 코드           | 1     | local file, Git 저장소, object storage, container image 의 Python file             |
| Deployment | 작업의 실행 환경과 실행 설정 | 1     | Prefect server DB 의 `deployment` table                                            |
| Schedule   | 매일 오전 6시 실행 규칙      | 1     | Prefect server DB 의 `deployment_schedule` table, Deployment 에 연결된 별도 record |
| Flow Run   | 실제 실행되는 작업 instance  | 주 7  | Prefect server DB 의 `flow_run` table                                              |

Prefect server DB 는 Prefect server 가 기동할 때 환경 변수 `PREFECT_SERVER_DATABASE_CONNECTION_URL` 이 가리키는 DB 이다. 예를 들어 이 값을 `postgresql+asyncpg://<USER>:<PASSWORD>@<POSTGRESQL_IP>:5432/prefect` 로 두면, Deployment, Schedule, Flow Run 은 PostgreSQL 의 `prefect` DB 에 저장된다.

네 용어를 포함한 Prefect 의 핵심 객체와 그 생성 방법은 아래 Table 6 이다.

Table 6. Prefect core objects

| Object     | Created By                                                  | Storage                                                            |
| :--------: | :---------------------------------------------------------: | :----------------------------------------------------------------: |
| Flow       | `@flow` 를 붙인 Python 함수                                 | Python file                                                        |
| Task       | `@task` 를 붙인 Python 함수                                 | Python file                                                        |
| Deployment | `deploy`, `serve`                                           | Prefect server DB                                                  |
| Schedule   | `deploy` 의 `cron`, `schedule` 인자                         | Prefect server DB                                                  |
| Automation | `deploy` 의 `triggers` 인자, Prefect UI                     | Prefect server DB                                                  |
| Flow Run   | Schedule, Automation, `run_deployment`, Flow 함수 직접 호출 | Prefect server DB                                                  |
| Task Run   | Flow Run 안의 Task 호출, `.delay`                           | Prefect server DB                                                  |
| Work Pool  | Prefect UI, API                                             | Prefect server DB                                                  |
| Work Queue | Prefect UI, API                                             | Prefect server DB                                                  |
| Worker     | `prefect worker start`                                      | 실행 host 의 process                                               |
| Block      | `Secret(...).save`, Prefect UI                              | Prefect server DB                                                  |
| Variable   | `Variable.set`, Prefect UI                                  | Prefect server DB                                                  |
| Result     | `persist_result=True`                                       | `result_storage` 가 가리키는 local file system 이나 object storage |

Table 6 의 객체 사이의 관계는 아래 Fig 2 이다.

```text
                       Schedule      Automation
                           |             |
                           v             v
Flow ------1:N------> Deployment ------1:N------> Flow Run ------1:N*-----> Task Run ---> Result, State
  |                                                  |
  +------1:N*-----> Task                             | routing
                                                     v
                                        Work Pool / Work Queue <---polling--- Worker

* Typical task structure inside a flow. A flow run without a deployment and a task run outside a flow are also possible.
```

Fig 2. Prefect core object relationships

## Appendix C. Code Example

Fig 1 을 Prefect 3.9.8 로 구현한 code 는 아래이다.

```python
__author__ = 'yRocket'
__version__ = "0.1.0+20261213"  # Semantic Versioning: Major.Minor.Patch+YYYYMMDD

import base64
import json
import subprocess
from datetime import datetime, time
from typing import Final, Literal, TypeAlias, get_args
from zoneinfo import ZoneInfo

import httpx
from prefect import flow, task, pause_flow_run, get_run_logger
from prefect.blocks.system import Secret
from prefect.deployments import run_deployment
from prefect.events import emit_event, DeploymentEventTrigger
from prefect.schedules import Cron
from prefect.variables import Variable

__all__ = ["reboot_review", "windows_reboot", "restart_jobs"]

Decision: TypeAlias = Literal["reboot", "skip"]
DECISIONS: Final[tuple[Decision, ...]] = get_args(Decision)
TZ: Final[str] = "America/Chicago"
REVIEW_CRON: Final[str] = "0 3 * * 0"  # Sunday 03:00, one hour before the reboot
REBOOT_AT: Final[time] = time(hour=4)  # Sunday 04:00 in TZ
APPROVAL_DEADLINE: Final[time] = time(hour=3, minute=55)  # the approval window closes before the reboot
REBOOT_DEPLOYMENT: Final[str] = "windows-reboot/windows-reboot"  # <flow name>/<deployment name>
AGENT_URL_VARIABLE: Final[str] = "reboot_agent_url"  # Prefect Variable: AI Agent endpoint
AGENT_TOKEN_SECRET: Final[str] = "reboot-agent-token"  # Prefect Secret block: AI Agent bearer token
REBOOT_EVENT: Final[str] = "reboot.completed"
SSH_CONNECT_TIMEOUT_SECONDS: Final[int] = 10
SSH_COMMAND_TIMEOUT_SECONDS: Final[int] = 120
REBOOT_FLAG: Final[str] = r"HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired"
STATUS_SCRIPT: Final[str] = (
    "$os = Get-CimInstance Win32_OperatingSystem; [pscustomobject]@{ "
    f"reboot_required = Test-Path '{REBOOT_FLAG}'; "
    "cpu_load_percent = (Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average; "
    "last_boot_utc = $os.LastBootUpTime.ToUniversalTime().ToString('o'); "
    "running_tasks = @(Get-ScheduledTask | Where-Object State -eq 'Running' | ForEach-Object TaskName) "
    "} | ConvertTo-Json -Compress")


def run_ssh(host: str, command: str) -> str:
    """Run a command on a Windows host over SSH; raise on a timeout or a non-zero exit."""
    done = subprocess.run(
        ["ssh", "-o", f"ConnectTimeout={SSH_CONNECT_TIMEOUT_SECONDS}", "-o", "BatchMode=yes", host, command],
        capture_output=True, text=True, check=True, timeout=SSH_COMMAND_TIMEOUT_SECONDS)
    return done.stdout.strip()


def run_powershell(host: str, script: str) -> str:
    """Run a PowerShell script on a Windows host; -EncodedCommand avoids shell quoting."""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return run_ssh(host=host, command=f"powershell -NoProfile -NonInteractive -EncodedCommand {encoded}")


@task
def collect_status(host: str) -> dict:  # step 1, also used in step 5 and step 6
    raw = run_powershell(host=host, script=STATUS_SCRIPT)
    if not raw:
        raise ValueError(f"empty status from {host}")
    status = json.loads(raw)
    if not isinstance(status.get("reboot_required"), bool):
        raise ValueError(f"unexpected status from {host}: {raw!r}")
    tasks = status.get("running_tasks")
    # ConvertTo-Json writes one running task as a string and none as null; keep the field a list.
    status["running_tasks"] = [] if tasks is None else [tasks] if isinstance(tasks, str) else tasks
    return status


@task(retries=2, retry_delay_seconds=30)
def ask_agent(host: str, status: dict) -> Decision:  # step 2
    url = Variable.get(AGENT_URL_VARIABLE)
    if not url:
        raise ValueError(f"Prefect Variable {AGENT_URL_VARIABLE!r} is not set")
    token = Secret.load(AGENT_TOKEN_SECRET).get()
    response = httpx.post(url, json={"host": host, "status": status},
                          headers={"Authorization": f"Bearer {token}"}, timeout=60)
    response.raise_for_status()
    if not response.text.strip():
        raise ValueError(f"empty body from the AI Agent: {response.status_code=}")
    decision = response.json().get("decision")
    if decision not in DECISIONS:
        raise ValueError(f"AI Agent returned {decision!r}; expected one of {DECISIONS}")
    return decision


@task
def reboot(host: str) -> datetime:  # step 5
    requested_at = datetime.now(ZoneInfo("UTC"))
    run_ssh(host=host, command="shutdown.exe /r /t 60")
    return requested_at


@task(retries=10, retry_delay_seconds=60)
def health_check(host: str, requested_at: datetime, services: list[str]) -> None:  # step 6
    status = collect_status.fn(host=host)
    if datetime.fromisoformat(status["last_boot_utc"]) <= requested_at:
        raise RuntimeError(f"{host} has not rebooted yet; last boot {status['last_boot_utc']}")
    if status["reboot_required"]:
        raise RuntimeError(f"{host} still requires a reboot; the update is not finished")
    stopped = [name for name in services
               if run_powershell(host=host, script=f"(Get-Service -Name '{name}').Status") != "Running"]
    if stopped:
        raise RuntimeError(f"{host}: services not running: {stopped}")


@flow
def reboot_review(host: str, services: list[str]) -> None:
    logger = get_run_logger()
    status = collect_status(host=host)
    if not status["reboot_required"]:
        logger.info(f"{host}: no reboot required")
        return
    if ask_agent(host=host, status=status) == "skip":
        logger.info(f"{host}: AI Agent chose skip")
        return
    today = datetime.now(ZoneInfo(TZ)).date()
    deadline = datetime.combine(today, APPROVAL_DEADLINE, tzinfo=ZoneInfo(TZ))
    timeout = int((deadline - datetime.now(ZoneInfo(TZ))).total_seconds())
    if timeout <= 0:
        raise RuntimeError(f"{host}: approval deadline {deadline.isoformat()} has passed")
    approved = pause_flow_run(wait_for_input=bool, timeout=timeout)  # step 3
    if not approved:
        logger.warning(f"{host}: reboot rejected by the operator")
        return
    reboot_at = datetime.combine(today, REBOOT_AT, tzinfo=ZoneInfo(TZ))
    run_deployment(name=REBOOT_DEPLOYMENT, parameters={"host": host, "services": services},
                   scheduled_time=reboot_at, timeout=0, as_subflow=False,
                   idempotency_key=f"reboot-{host}-{reboot_at.date().isoformat()}")  # step 4


@flow
def windows_reboot(host: str, services: list[str]) -> None:
    logger = get_run_logger()
    if not collect_status(host=host)["reboot_required"]:  # step 5: a run that comes twice reboots once
        logger.info(f"{host}: already rebooted")
        return
    requested_at = reboot(host=host)
    health_check(host=host, requested_at=requested_at, services=services)
    emit_event(event=REBOOT_EVENT, resource={"prefect.resource.id": f"windows.host.{host}"},
               payload={"host": host})  # step 7


@flow
def restart_jobs(host: str, scheduled_task: str) -> None:  # step 8
    run_ssh(host=host, command=f"schtasks /Run /TN \"{scheduled_task}\"")


if __name__ == '__main__':
    SOURCE = "https://github.com/<OWNER>/<REPO>.git"
    flow.from_source(source=SOURCE, entrypoint="windows_reboot.py:reboot_review").deploy(
        name="reboot-review", work_pool_name="<WORK_POOL>", schedule=Cron(REVIEW_CRON, timezone=TZ),
        parameters={"host": "<HOST>", "services": ["<SERVICE>"]})
    flow.from_source(source=SOURCE, entrypoint="windows_reboot.py:windows_reboot").deploy(
        name="windows-reboot", work_pool_name="<WORK_POOL>", concurrency_limit=1)
    flow.from_source(source=SOURCE, entrypoint="windows_reboot.py:restart_jobs").deploy(
        name="restart-jobs", work_pool_name="<WORK_POOL>",
        triggers=[DeploymentEventTrigger(expect={REBOOT_EVENT}, match={"prefect.resource.id": "windows.host.*"},
                                         parameters={"host": "{{ event.payload.host }}",
                                                     "scheduled_task": "<TASK_NAME>"})])
```

Fig 1 의 각 step 에 code 가 적용되는 방법은 아래 Table 7 이다.

Table 7. Code applied to each step of Fig 1

| Step     | Code                                        | How                                                                                                                                                        |
| :------: | :-----------------------------------------: | :--------------------------------------------------------------------------------------------------------------------------------------------------------: |
| schedule | `Cron(REVIEW_CRON, timezone=TZ)`            | Deployment "reboot-review" 를 America/Chicago 시간 일요일 03:00 에 실행                                                                                    |
| step 1   | `collect_status`                            | SSH 로 PowerShell 을 실행해 `RebootRequired` registry key, CPU 부하, 실행 중인 예약 작업, 마지막 boot 시각을 JSON 으로 받음                                |
| step 2   | `ask_agent`                                 | Variable `reboot_agent_url` 의 AI Agent endpoint 에 host 상태를 보내고 Secret block `reboot-agent-token` 의 token 으로 인증해 `reboot` 또는 `skip` 을 받음 |
| step 3   | `pause_flow_run(wait_for_input=bool)`       | flow run 을 멈추고 운영자가 Prefect UI 에서 넣은 승인 값을 받음, 03:55 까지 답이 없으면 flow run 실패                                                      |
| step 4   | `run_deployment`                            | Deployment "windows-reboot" 의 flow run 을 당일 04:00 으로 예약, host 와 날짜로 만든 idempotency key 로 중복 예약 방지                                     |
| step 5   | `windows_reboot`,<br>`reboot`               | `concurrency_limit=1` 로 한 번에 하나만 실행, `RebootRequired` 를 다시 확인한 뒤 `shutdown.exe /r /t 60` 실행                                              |
| step 6   | `health_check`                              | boot 시각이 요청 시각보다 늦고, `RebootRequired` 가 없고, service 가 모두 `Running` 일 때까지 60 초 간격으로 최대 10 번 재시도                             |
| step 7   | `emit_event`                                | `reboot.completed` event 에 host 를 payload 로 담아 보냄                                                                                                   |
| step 8   | `restart_jobs`,<br>`DeploymentEventTrigger` | event 의 `payload.host` 로 Deployment "restart-jobs" 를 실행하고 `schtasks /Run` 으로 예약 작업을 다시 시작                                                |

- `if __name__ == '__main__':` 아래의 세 `deploy` 호출이 Deployment 세 개를 Prefect server 에 등록한다. `<OWNER>`, `<REPO>`, `<WORK_POOL>`, `<HOST>`, `<SERVICE>`, `<TASK_NAME>` 은 실제 값으로 바꾼다.
- 등록 전에 AI Agent endpoint 를 담은 Variable `reboot_agent_url` 과 token 을 담은 Secret block `reboot-agent-token` 을 만든다.
- AI Agent 는 `{"host": ..., "status": {...}}` 를 받아 `{"decision": "reboot"}` 또는 `{"decision": "skip"}` 을 돌려주는 HTTP endpoint 이다.
- SSH 는 연결 10 초, 명령 120 초를 넘기면 실패로 끝나고, task 의 `retries` 가 있으면 다시 실행된다.
