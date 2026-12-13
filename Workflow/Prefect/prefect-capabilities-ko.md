# Prefect Capabilities
Version 0 | Created: 2026-12-13 | Updated: 2026-12-13 12:24 UTC

- [1. Purpose](#1-purpose)
- [2. Summary](#2-summary)
- [3. Capability Taxonomy](#3-capability-taxonomy)
- [4. Application](#4-application)
- [5. Implementation](#5-implementation)
    - [5.1 Recurring Execution](#51-recurring-execution)
- [Appendix A. Terminology](#appendix-a-terminology)
- [Appendix B. Windows Update Reboot](#appendix-b-windows-update-reboot)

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
    - 반복 실행은 Deployment 하나에 Schedule 하나를 두고, 실행할 때마다 Flow Run 이 하나씩 생긴다.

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

| Application Area            | Typical Use                        |
| :-------------------------: | :--------------------------------: |
| AI Agent Orchestration      | Multi-Agent 실행과 협업 관리       |
| MLOps                       | 모델 학습, 검증, 배포, 재학습      |
| AIOps                       | 시스템 이상 감지와 자동 복구       |
| IT Operations               | Windows Update, Reboot, Backup     |
| Data Engineering            | 데이터 수집, 전처리, ETL           |
| Distributed Computing       | 여러 PC 와 GPU server 의 작업 분배 |
| Business Process Automation | 업무 자동화와 승인 관리            |
| Self-healing Systems        | 장애 감지, 대응, 복구, 검증        |

## 5. Implementation

AI Agent 가 무엇을 수행할지 판단하면, Prefect 는 그 작업을 언제, 어디서, 어떤 순서로, 어떤 조건에서 실행하고 실패 시 어떻게 복구할지를 관리한다. 이 역할 분담을 Windows Update 재부팅에 적용한 구현 기술은 [Appendix B](#appendix-b-windows-update-reboot) 에 있다.

### 5.1 Recurring Execution

매일 오전 6시에 실행하려면 Deployment 하나를 등록하고, 그 Deployment 가 주 7 번 실행된다. 7 개의 작업을 따로 등록하지 않는다.

Table 3. Objects for a daily 06:00 run

| Term       | Meaning                      | Count |
| :--------: | :--------------------------: | :---: |
| Flow       | 수행할 작업의 코드           | 1     |
| Deployment | 작업의 실행 환경과 실행 설정 | 1     |
| Schedule   | 매일 오전 6시 실행 규칙      | 1     |
| Flow Run   | 실제 실행되는 작업 instance  | 주 7  |

---

## Appendix A. Terminology

- **Deployment**: Flow 의 실행 환경과 실행 설정을 묶어 등록한 것.
- **Flow**: 수행할 작업의 코드.
- **Flow Run**: Deployment 가 한 번 실행되어 생긴 작업 instance.
- **Human-in-the-Loop**: 실행 도중 사람의 승인이나 개입을 받는 기능.
- **Orchestrator**: 여러 작업의 실행 순서, 조건, 실패 시 복구를 관리하는 system.
- **Schedule**: Deployment 를 언제 실행할지 정한 규칙.

## Appendix B. Windows Update Reboot

Windows Update 뒤 재부팅이 필요한 원격 PC 를 일요일 오전 4시에 재부팅하고 확인하는 기능과 그 구현 기술은 아래이다.

Table 4. Implementation technologies for a Windows Update reboot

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
