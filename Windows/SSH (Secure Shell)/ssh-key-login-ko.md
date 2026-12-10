# SSH Key Login from Windows 11 to Linux
Version 1 | Created: 2026-12-10 | Updated: 2026-12-10 12:26 UTC

## 1. Purpose

**Problem Statement**:<br>
Windows 11 local PC 에서 원격 Linux server 로 ssh 접속할 때마다 원격 비밀번호를 입력해야 한다.

**Goal**:<br>
Local PC 에서 `ssh myserver` 한 줄로 비밀번호 없이 원격 Linux server 에 접속한다.

**Non-Goal**:

- 원격 Linux server 의 sshd 설치와 설정은 다루지 않는다.
- 원격 server 의 비밀번호 login 차단은 다루지 않는다.

## 2. Summary

- Local PC 에서 ed25519 key pair 를 만들고, 공개키를 원격의 `~/.ssh/authorized_keys` 에 등록한 뒤, `~/.ssh/config` 에 alias 를 두면 `ssh myserver` 로 비밀번호 없이 접속한다.
- 모든 명령은 local PowerShell 에서 입력하며, 원격 Linux 에서 직접 입력하는 단계는 없다.

## 3. Key Login Setup

다섯 단계와 각 단계의 실행 위치는 아래 Table 1 이다. 🖥️ 는 Windows 11 local PC, 🐧 는 원격 Linux server 이다.

Table 1. Steps and execution location

| Step | Task                    | Execution location                         | Note                                                         |
| :--: | :---------------------: | :----------------------------------------: | :----------------------------------------------------------: |
| 1    | 키 생성                 | 🖥️ local PowerShell                         | 개인키와 공개키가 local `C:\Users\<USER>\.ssh\` 에 생김       |
| 2    | 공개키를 server 에 등록 | 🖥️ local PowerShell 에서 입력, 🐧 원격에서 실행 | 원격 비밀번호를 1 회 입력                                     |
| 3    | config 에 alias 등록    | 🖥️ local 파일 편집                          | `C:\Users\<USER>\.ssh\config`                                |
| 4    | agent 에 키 load        | 🖥️ local 관리자 PowerShell                  | passphrase 를 설정했을 때만. Bitwarden SSH agent 를 쓰면 생략 |
| 5    | 접속 test               | 🖥️ local PowerShell 에서 입력, 🐧 원격에서 실행 | `ok` 가 출력되면 완료                                         |

### 3.1 Key generation

🖥️ local PowerShell 에서 ed25519 key pair 를 만든다. 개인키 `id_ed25519` 와 공개키 `id_ed25519.pub` 가 `C:\Users\<USER>\.ssh\` 에 생긴다.

```powershell
# PowerShell
ssh-keygen -t ed25519 -C "my-pc" -f "$env:USERPROFILE\.ssh\id_ed25519"
```

### 3.2 Public key registration

🖥️ local PowerShell 에서 입력하지만, 따옴표 안의 `mkdir ... authorized_keys` 부분은 ssh 를 통해 🐧 원격에서 실행된다. 그 결과 원격의 `~/.ssh/authorized_keys` 에 공개키가 추가된다. 이때 원격 비밀번호를 1 회 입력한다.

```powershell
# PowerShell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519.pub" | ssh <REMOTE_USER>@<REMOTE_IP> "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
```

### 3.3 Alias in config

🖥️ local 파일 `C:\Users\<USER>\.ssh\config` 에 아래 block 을 추가한다. 이후 `<REMOTE_USER>@<REMOTE_IP>` 대신 alias `myserver` 로 접속한다.

```text
# C:\Users\<USER>\.ssh\config
Host myserver
    HostName <REMOTE_IP>
    User <REMOTE_USER>
    Port 22
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
```

### 3.4 Key load into ssh-agent

3.1 에서 passphrase 를 설정했을 때만 한다. Bitwarden SSH agent 를 쓰면 이 단계를 생략한다. 🖥️ local 관리자 PowerShell 에서 ssh-agent service 를 자동 시작으로 바꾸고 시작한다.

```powershell
# PowerShell (Administrator)
Get-Service ssh-agent | Set-Service -StartupType Automatic -PassThru | Start-Service
```

이어서 개인키를 ssh-agent 에 load 한다. passphrase 를 1 회 입력한다.

```powershell
# PowerShell
ssh-add "$env:USERPROFILE\.ssh\id_ed25519"
```

### 3.5 Connection test

🖥️ local PowerShell 에서 입력하면 🐧 원격에서 `echo ok` 가 실행된다. `BatchMode=yes` 는 비밀번호와 passphrase 를 묻지 않으므로, `ok` 가 출력되면 비밀번호 없는 접속이 완료된 것이다.

```powershell
# PowerShell
ssh -o BatchMode=yes myserver "echo ok"
```

---

## Appendix A. Terminology

- **alias**: `~/.ssh/config` 의 `Host` 에 적은 이름. `ssh <alias>` 로 접속하면 그 block 의 `HostName`, `User`, `Port`, `IdentityFile` 이 적용된다.
- **authorized_keys**: 원격 server 사용자의 `~/.ssh/` 에 있는 파일. 이 파일에 적힌 공개키와 짝인 개인키를 가진 client 는 비밀번호 없이 login 한다.
- **Bitwarden SSH agent**: Bitwarden 이 vault 에 저장한 SSH key 를 ssh client 에 제공하는 agent.
- **ed25519**: Curve25519 기반 EdDSA 서명 알고리즘. SSH key 종류의 하나.
- **passphrase**: 개인키 파일을 암호화하는 문자열. 설정하면 개인키를 쓸 때마다 입력하거나 ssh-agent 에 load 해 둔다.
- **SSH**: Secure Shell. Network 로 원격 server 에 암호화된 연결로 login 하고 명령을 실행하는 protocol (IETF RFC 4251).
- **ssh-agent**: 개인키를 memory 에 load 해 두고 ssh client 에 서명을 제공하는 Windows service.
