# Prefect Capabilities
Version 5 | Created: 2026-12-13 | Updated: 2026-12-13 12:48 UTC

- [1. Purpose](#1-purpose)
- [2. Summary](#2-summary)
- [3. Capability Taxonomy](#3-capability-taxonomy)
- [4. Application](#4-application)
- [5. Implementation](#5-implementation)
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

Table 4. Objects for a daily 06:00 run

| Term       | Meaning                      | Count | Storage                                |
| :--------: | :--------------------------: | :---: | :------------------------------------: |
| Flow       | 수행할 작업의 코드           | 1     | Git 저장소의 코드 file                 |
| Deployment | 작업의 실행 환경과 실행 설정 | 1     | Prefect server DB                      |
| Schedule   | 매일 오전 6시 실행 규칙      | 1     | Prefect server DB 의 Deployment record |
| Flow Run   | 실제 실행되는 작업 instance  | 주 7  | Prefect server DB                      |

Prefect server DB 는 Prefect server 가 기동할 때 환경 변수 `PREFECT_SERVER_DATABASE_CONNECTION_URL` 이 가리키는 DB 이다. 예를 들어 이 값을 `postgresql+asyncpg://<USER>:<PASSWORD>@<POSTGRESQL_IP>:5432/prefect` 로 두면, Deployment, Schedule, Flow Run 은 PostgreSQL 의 `prefect` DB 에 저장된다.

## Appendix C. Windows Update Reboot

Windows Update 뒤 재부팅이 필요한 원격 PC 를 일요일 오전 4시에 재부팅하고 확인하는 기능과 그 구현 기술은 아래이다.

Table 5. Implementation technologies for a Windows Update reboot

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
