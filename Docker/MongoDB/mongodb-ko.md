# MongoDB — Document Database
Rev. 59 | Created: 2026-06-15 | Updated: 2026-12-12 04:17 CST

MongoDB 는 이 스택에서 **document 데이터베이스**로 쓰입니다. [DB-Engines 랭킹](https://db-engines.com/en/ranking) 기준 **2026년 현재 관계형 (relational) DB 를 제외하면 가장 인기 있는 DB 엔진** 으로, 비관계형 (NoSQL) 계열에서 1위입니다. 데이터를 행·열의 테이블이 아니라 **document (JSON 형태의 BSON)** 로 저장하며, 한 인스턴스 안에서 `yControl` · `yImprove` 같은 여러 **논리 DB** 를 함께 운영합니다. 각 DB 는 **collection** (관계형 DB 의 테이블에 해당) 을 담고, collection 은 document 를 담습니다. PostgreSQL 과 달리 빈 DB·collection 을 미리 만들지 않고, **첫 쓰기 (insert) 시점에 자동 생성** 됩니다.

## 1. Role

MongoDB 는 schema 가 고정되지 않은 애플리케이션 document 를 저장하는 데 쓰입니다. 이 스택이 쓰는 논리 DB 와 collection 예시는 다음과 같습니다 (collection 은 코드가 처음 쓸 때 생깁니다).

Table 1. Logical databases and collections

| Database | Collections |
| :---: | :---: |
| `yControl` | `heatbeat` · `schedule_board` · `schedule_log` · `project_log` · `watching_usa` |
| `yImprove` | `heatbeat` · `macro_trend` · `micro_trend` · `real_time_news__ebest` |

> PostgreSQL 의 init SQL 처럼 DB 를 미리 만드는 단계가 **없습니다** — MongoDB 는 document 를 처음 insert 하는 순간 그 DB 와 collection 을 자동으로 만듭니다. 인프라는 인증이 켜진 빈 인스턴스까지만 준비합니다.

## 2. Docker Setup

MongoDB 는 도커 컨테이너로 실행됩니다. `docker compose up -d` 를 실행하면 도커가 `mongo:7` 이미지를 내려받아 컨테이너로 띄우므로, **MongoDB 를 호스트에 따로 설치할 필요가 없습니다.** 컨테이너가 **데이터 볼륨이 빈 최초 기동** 일 때 `MONGO_INITDB_ROOT_USERNAME` / `MONGO_INITDB_ROOT_PASSWORD` 로 `admin` DB 에 루트 계정을 만들고 인증을 켭니다.

이 컨테이너는 같은 호스트의 다른 서비스 (예: REST API) 가 `mongo` 라는 **서비스명으로 접속** 하도록 공유 네트워크 `mlops` 에 붙습니다. 따라서 컨테이너를 띄우기 전에 그 네트워크가 있어야 합니다.

#### Yaml

```yaml
# docker-compose.yml
# __version__ = "0.0.13"

name: mongodb                       # Fix the project name (prefix of container and volume names).

services:
  mongo:
    image: mongo:7
    # enforce authentication (root user already created in the volume) and run as a single-member replica set rs0,
    # so that the oplog exists for change streams. --auth with --replSet requires a keyfile; regenerated at every start.
    command: ["bash", "-c", "rm -f /tmp/keyfile && head -c 756 /dev/urandom | base64 > /tmp/keyfile && chmod 400 /tmp/keyfile && chown 999:999 /tmp/keyfile && exec docker-entrypoint.sh mongod --auth --replSet rs0 --keyFile /tmp/keyfile"]
    env_file:
      - docker-compose.env_example          # injects MONGO_INITDB_ROOT_USERNAME / MONGO_INITDB_ROOT_PASSWORD
    ports:
      - "27017:27017"               # expose for host python/tools and other machines to connect
    volumes:
      - mongo-data:/data/db
    healthcheck:
      # ping needs no authentication even when auth is enabled, so no credentials here
      test: ["CMD-SHELL", "mongosh --quiet --eval 'db.adminCommand({ ping: 1 })'"]
      interval: 5s
      retries: 10
    networks:
      - mlops
    restart: unless-stopped
    logging:
      driver: json-file             # default driver. stores stdout logs as JSON files.
      options:
        max-size: "10m"             # rotate when a single file exceeds 10MB.
        max-file: "10"              # keep up to 10 files, deleting the oldest first.

volumes:
  mongo-data:

networks:
  mlops:
    external: true
```

- `name: mongodb` 는 프로젝트명을 파일에 고정합니다. 이 값이 컨테이너·볼륨 이름의 앞가지가 되므로, `-p` 를 붙이지 않아도 (혹은 다른 폴더에서 띄워도) 항상 같은 프로젝트·같은 볼륨에 붙어 등록한 데이터가 어긋나지 않습니다.
- `image: mongo:7` 은 공식 MongoDB 7 이미지를 사용한다는 뜻입니다.
- `command` 는 인증 (`--auth`) 을 켠 채 mongod 를 member 하나짜리 replica set `rs0` (`--replSet rs0`) 으로 띄웁니다. 인증과 replica set 을 함께 쓰면 member 사이 인증용 keyfile (`--keyFile`) 이 필요하므로, 기동할 때마다 `/tmp/keyfile` 을 새로 만들고 mongod 실행 계정 (uid 999) 만 읽을 수 있게 합니다. Replica set 으로 띄우는 목적은 [Replica Set](#replica-set) 에 적습니다.
- `env_file` 은 루트 계정 (`MONGO_INITDB_ROOT_USERNAME` / `MONGO_INITDB_ROOT_PASSWORD`) 을 yml 에 평문으로 두지 않고 `docker-compose.env_example` 에서 읽어 주입합니다.
- `ports: "27017:27017"` 는 호스트 파이썬·도구와 다른 컴퓨터가 접속할 수 있도록 27017 포트를 노출합니다.
- `volumes: mongo-data:/data/db` 는 DB 데이터를 named volume 에 영속 저장하여, 컨테이너를 지워도 데이터가 보존되게 합니다.
- `healthcheck` 는 `mongosh` 로 `db.adminCommand({ ping: 1 })` 을 보내 기동 완료를 확인합니다. `ping` 은 인증이 켜져 있어도 계정 없이 응답하므로 명령에 계정을 넣지 않습니다.
- `networks: mlops` 는 같은 호스트의 다른 서비스가 `mongo` 서비스명으로 접속하도록 공유 외부 네트워크에 연결합니다.
- `restart: unless-stopped` 는 컨테이너가 abnormal exit 으로 종료되어도 자동으로 다시 띄웁니다 (사용자가 직접 멈춘 경우는 제외합니다).
- `logging` 은 stdout 로그를 저장하는 `json-file` 드라이버에 회전 (rotation) 을 걸어, 파일 하나가 `max-size` (10MB) 를 넘으면 새 파일로 바꾸고 최대 `max-file` (10개) 까지만 보관합니다. 생략하면 로그가 무한정 커집니다. 로그 파일의 실제 위치는 `docker inspect --format '{{.LogPath}}' <Project Name>-mongo-1` 로 확인하고, 내용은 `docker logs <Project Name>-mongo-1` 으로 봅니다.

#### Execution Command

컨테이너는 공유 네트워크 `mlops` 에 붙습니다. 그 네트워크를 준비하는 방법이 구성에 따라 둘로 갈립니다.

**(A) 단일 호스트 (bridge)** — 모든 컨테이너가 한 머신에 있으면 로컬 bridge `mlops` 를 만들어 씁니다.

```powershell
# create the shared bridge network (ignore the error if it already exists), then start the container.
docker network create mlops
docker compose up -d
```

**(B) 다중 머신 (Swarm overlay)** — 여러 머신에 나뉘면 `mlops` 를 **Docker Swarm 의 overlay** 로 미리 (클러스터 구성 시 1회) 만들어 두고, 여기서는 `docker network create` 로 만들지 않습니다 (bridge 를 만들면 overlay 를 가립니다).

```powershell
# the overlay network mlops must already exist (created once via Docker Swarm); just start the container.
docker compose up -d
```

- `docker compose up -d` — 컨테이너를 띄웁니다. 프로젝트명은 yml 의 `name: mongodb` 로 고정돼 있어 `-p` 가 필요 없습니다.
- `-d` — 백그라운드 (detached) 로 실행합니다.

`docker compose up` 으로 뜬 컨테이너 이름은 `<Project Name>-<Service Name>-<Replica Number>` 형식이며, Replica Number 는 보통 `1` 이지만 `--scale <service>=3` 처럼 늘리면 `-2`·`-3` 이 추가됩니다.

PostgreSQL 의 init SQL 같은 **DB 생성 단계가 없습니다** — DB·collection 은 첫 insert 때 자동으로 생성됩니다.

> ⚠️ 루트 계정은 볼륨이 **빈 최초 기동 때만** 만들어집니다. 이미 데이터가 있는 볼륨에서는 `MONGO_INITDB_*` 를 바꿔도 반영되지 않으므로, 계정을 다시 설정하려면 볼륨을 비우거나 (`docker compose down -v`) 아래 [§4](#4-granular-database-access-control) 처럼 `mongosh` 로 수동 생성합니다.

### Data Location

  `mongo-data` 는 named volume 이라 저장 위치를 Docker 가 정합니다. 실제 경로는 OS 마다 다릅니다.

  Table 2. Volume location by OS

  | OS | Location |
  | :---: | :---: |
  | Linux | `/var/lib/docker/volumes/<Project Name>_mongo-data/_data` |
  | Windows 11 (Docker Desktop) | WSL2 VM 내부에 저장되어 `C:\` 경로로는 직접 보이지 않음 |

  위치는 다음 명령으로 확인합니다 (출력의 `Mountpoint` 가 실제 경로입니다).

  ```bash
  docker volume inspect <Project Name>_mongo-data
  ```

  데이터를 **직접 지정한 로컬 폴더**에 두려면 named volume 대신 bind mount 를 씁니다. 왼쪽을 `.` 이나 절대 경로로 적으면 됩니다.

  #### Yaml

  ```yaml
  # docker-compose.yml
  services:
    mongo:
      volumes:
        - ./mongo-data:/data/db    # store in a mongo-data folder next to the compose file (directly accessible)

  # if you use only bind mount, the named volume declaration below is unnecessary.
  ```

  - `volumes: - ./mongo-data:/data/db` — bind mount 으로 호스트 폴더 (`./mongo-data`) 를 컨테이너 경로 (`/data/db`) 에 직접 매핑합니다 (named volume 대신).

### Credentials

  접속 계정은 `docker-compose.env_example` 한 곳에 모으고, 컨테이너는 `env_file` 로 읽으며 호스트 파이썬은 같은 값을 환경변수로 올려 `os.environ` 에서 읽습니다. 실제 값이 담긴 `docker-compose.env_example` 은 `.gitignore` 로 git 추적에서 제외하고, placeholder 만 담은 `docker-compose.env` 를 커밋합니다.

  ```dotenv
  # docker-compose.env  (all values are CHANGE_ME placeholders — do not expose real values)
  MONGO_INITDB_ROOT_USERNAME=CHANGE_ME
  MONGO_INITDB_ROOT_PASSWORD=CHANGE_ME
  ```

  - compose 파일의 컨테이너 셸 명령 안에서 위 값을 참조할 때는 `$$MONGO_INITDB_ROOT_USERNAME` 처럼 `$$` 로 적습니다. `$$` 는 compose 가 `$` 로 바꿔 컨테이너 셸이 `env_file` 값으로 확장하며, `$` 단독은 compose 가 먼저 가로채므로 쓰지 않습니다.
  - 호스트 파이썬용 연결 문자열 (URI) 은 `mongodb://<user>:<password>@<host>:27017/?authSource=admin` 형식으로 만들어 환경변수 (예: `MONGODB_URI`) 로 둡니다.
  - 루트·일반 사용자는 `admin` DB 에 만들어지므로, 그 계정으로 인증할 때는 `authSource=admin` 이 필요합니다.
  - 모든 `CHANGE_ME` 는 강한 계정/비밀번호로 교체하고, 실제 `docker-compose.env_example` 은 git 이 아니라 안전한 채널로 공유합니다.

### Replica Set

  이 인스턴스는 member 하나짜리 replica set `rs0` 으로 동작합니다. Change stream 은 oplog (`local.oplog.rs`) 를 읽는데 oplog 는 replica set member 에만 있으므로, collection 에 document 가 추가될 때 client 가 바로 받으려면 replica set 이어야 합니다. Member 가 하나이므로 복제본은 생기지 않고, 그 member 가 primary 가 되어 모든 쓰기를 oplog 에 기록합니다.

  `--replSet rs0` 으로 처음 기동한 뒤 한 번만 replica set 을 초기화합니다. 초기화 설정은 data volume 의 `local` DB 에 저장되므로 재기동이나 container 재생성 뒤에는 다시 실행하지 않습니다.

  ```bash
  # (1) initiate once — the member host is localhost:27017.
  docker exec mongodb-mongo-1 \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
    --quiet --eval "rs.initiate({ _id: 'rs0', members: [{ _id: 0, host: 'localhost:27017' }] })"

  # (2) check — 'rs0' and 'true' mean the member is the primary of rs0.
  docker exec mongodb-mongo-1 \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
    --quiet --eval "db.hello().setName + ' ' + db.hello().isWritablePrimary"
  ```

  - Member host 를 `localhost:27017` 로 등록했으므로, 같은 호스트의 client 는 연결 문자열을 바꾸지 않고 접속합니다.
  - 다른 container (`mongo` 서비스명) 나 다른 컴퓨터의 client 는 연결 문자열에 `directConnection=true` 를 붙입니다. 붙이지 않으면 driver 가 replica set 이 알려 준 `localhost:27017` 로 다시 접속하려다 실패합니다.
  - Keyfile 은 member 사이 인증에 쓰이므로 member 하나에서는 기동마다 새로 만들어도 됩니다. Member 를 더 붙이려면 모든 member 가 같은 keyfile 을 읽도록 고정한 파일을 mount 해야 합니다.

## 3. Access

컨테이너가 27017 을 노출하므로, 호스트나 다른 컴퓨터에서 표준 MongoDB 클라이언트로 접속할 수 있습니다. 접속 정보는 코드에 기록하지 말고 환경변수나 파라미터로 주입합니다 ([§2 Credentials](#credentials) 참고). 루트·일반 사용자는 `admin` DB 에 만들어지므로 연결 문자열에 **`authSource=admin`** 을 붙입니다. 다른 container 나 다른 컴퓨터에서 접속할 때는 [Replica Set](#replica-set) 에 적은 대로 **`directConnection=true`** 도 붙입니다 (예: `mongodb://<user>:<password>@<host>:27017/?authSource=admin&directConnection=true`).

### Python (`pymongo`)

  ```python
  import os
  from pymongo import MongoClient

  # URI example: mongodb://<user>:<password>@<host>:27017/?authSource=admin
  client = MongoClient(os.environ["MONGODB_URI"])
  db = client["yControl"]                                            # select the DB (created on first write if absent)
  db["schedule_board"].insert_one({"task": "demo", "done": False})  # the collection is auto-created too
  for doc in db["schedule_board"].find({"done": False}):
      print(doc)
  ```

### CLI (`mongosh`)

  ```powershell
  # use localhost for the host on the same PC, or the server's IP/hostname on another.
  mongosh "mongodb://<user>:<password>@<host>:27017/?authSource=admin"

  # use the container's mongosh directly (when not installed on the host)
  docker compose exec mongo mongosh -u <user> -p <password> --eval "show dbs"
  ```

  > collection 은 인프라에서 만들지 않고 **코드에서 첫 쓰기 때 자동으로 만들어집니다**. 인프라는 인증이 켜진 빈 인스턴스까지만 준비합니다.

## 4. Granular Database Access Control

루트 계정 (`MONGO_INITDB_ROOT_USERNAME`) 은 모든 DB 에 전권을 가지므로 **팀원·서비스에게 직접 주지 않습니다.** 대신 MongoDB 의 **user** 를 만들어 **DB 별로 읽기 전용 / 읽기·쓰기** 권한을 좁혀 부여합니다. MongoDB 는 **role** 로 권한을 제어하며, 내장 role `read` (읽기 전용)·`readWrite` (읽기·쓰기) 를 DB 단위로 지정합니다.

아래는 루트 계정으로 `admin` DB 에 접속해 실행합니다.

```powershell
docker compose exec mongo mongosh -u <root-user> -p <root-password> --authenticationDatabase admin
```

```javascript
// (1) create a user — assign roles per DB. user info is stored in the admin DB.
use admin
db.createUser({
  user: "analyst",
  pwd:  "CHANGE_ME",
  roles: [
    { role: "readWrite", db: "yControl" },   // yControl: read/write
    { role: "read",      db: "yImprove" }     // yImprove: read-only
  ]
})

// (2) check · modify · delete
db.getUser("analyst")                                                  // check permissions
db.grantRolesToUser("analyst", [{ role: "read", db: "yReport" }])      // add a role
db.revokeRolesFromUser("analyst", [{ role: "read", db: "yImprove" }])  // revoke a role
db.dropUser("analyst")                                                 // delete the user
```

- 이 사용자는 연결 문자열에 `authSource=admin` 을 붙여 인증합니다 (`mongodb://analyst:<pwd>@<host>:27017/yControl?authSource=admin`). 사용자 정보가 `admin` DB 에 있기 때문입니다.
- 내장 role 은 DB 단위입니다 — `read`·`readWrite` 외에 관리용 `dbAdmin`·`dbOwner`, 인스턴스 전역 `readAnyDatabase`·`root` 등이 있습니다. 팀원에게는 보통 필요한 DB 에 `read` / `readWrite` 만 줍니다.

## Appendix A. Terminology

- **authSource** — 사용자 자격증명이 저장된 DB. 사용자를 `admin` 에 만들면 연결 시 `authSource=admin` 을 지정합니다.
- **change stream** — collection 의 변경 (insert·update 등) 을 client 에 바로 전달하는 기능. oplog 를 읽으므로 replica set 에서만 동작합니다.
- **collection** — document 를 담는 그릇 (관계형 DB 의 테이블에 해당). schema 가 고정되지 않습니다.
- **database** — collection 을 담는 최상위 논리 단위 (관계형 DB 의 database 에 해당). 첫 쓰기 때 자동 생성됩니다.
- **directConnection** — 연결 문자열 option. `true` 이면 driver 가 replica set 이 알려 준 member 주소 대신 적은 주소로만 접속합니다.
- **document** — MongoDB 의 기본 레코드. 필드-값 쌍으로 이뤄진 JSON 형태이며 내부적으로 **BSON** (Binary JSON) 으로 저장됩니다.
- **keyfile** — replica set member 끼리 서로를 인증할 때 쓰는 공유 비밀 파일. 인증과 replica set 을 함께 켜면 필요합니다.
- **mongosh** — MongoDB Shell. MongoDB 에 접속해 명령을 실행하는 공식 CLI 이며, `mongo:7` 이미지에 함께 들어 있습니다.
- **oplog** — primary 가 모든 쓰기를 순서대로 기록하는 `local.oplog.rs` collection. Secondary 는 이것을 읽어 복제하고, change stream 도 이것을 읽습니다.
- **primary** — replica set 에서 쓰기를 받는 member. Member 가 하나이면 그 member 가 primary 입니다.
- **replica set** — 같은 data 를 나눠 가진 mongod member 들의 묶음. Primary 의 oplog 를 secondary 가 뒤따라 적용해 복제합니다.

## Appendix B. MongoDB CLI

`mongosh` 로 DB·collection·document·사용자를 다룹니다. 이 문서에서 쓰는 주요 명령만 정리합니다.

Table 3. mongosh commands

| Category | Command | Description |
| :---: | :---: | :---: |
| Connect | `mongosh "mongodb://<user>:<pwd>@<host>:27017/?authSource=admin"` | 인증과 함께 접속합니다. |
| Connect | `docker compose exec mongo mongosh -u <user> -p <pwd>` | 컨테이너 안의 mongosh 로 접속합니다. |
| Database | `show dbs` · `use <db>` · `db.dropDatabase()` | DB 목록·선택·삭제. |
| Collection | `show collections` · `db.createCollection("<c>")` | collection 목록·생성 (보통 첫 insert 로 자동 생성). |
| Write | `db.<c>.insertOne({...})` · `db.<c>.insertMany([...])` | document 삽입. |
| Read | `db.<c>.find({<filter>})` · `db.<c>.findOne({...})` · `db.<c>.countDocuments({...})` | 조회. |
| Update | `db.<c>.updateOne({<filter>}, { $set: {...} })` | 수정. |
| Delete | `db.<c>.deleteOne({<filter>})` · `db.<c>.deleteMany({...})` | 삭제. |
| Index | `db.<c>.createIndex({ <field>: 1 })` | 인덱스 생성. |
| User | `db.createUser({...})` · `db.getUsers()` · `db.dropUser("<u>")` | 사용자 관리 (`admin` DB 에서). |
| Admin | `db.adminCommand({ ping: 1 })` | server 상태 확인 (healthcheck 와 동일). |
| Replica Set | `rs.initiate({...})` · `rs.status()` · `db.hello().setName` | replica set 초기화·상태·이름 확인. |

> mongosh 안에서 `db` 는 현재 선택된 DB (`use <db>`) 를 가리킵니다. 사용자 생성·조회는 `use admin` 후 실행합니다.

## Appendix C. Verification

기동한 MongoDB 가 정상인지 빠르게 확인하는 절차입니다. 확인 명령을 컨테이너 안에서 실행하는 방법은 두 가지이며, **대상을 가리키는 방식**이 다릅니다.

Table 4. docker compose exec and docker exec

| Aspect | `docker compose exec` | `docker exec` |
| :---: | :---: | :---: |
| Target | compose 의 **service 이름** (`mongo`) | 실제 **container 이름** (`mongodb-mongo-1`) |
| Needs compose file | 예 — `-f` 로 파일을, 또는 해당 폴더에서 | 아니요 — container 만 있으면 어디서나 |
| Scaling | `--scale` 로 늘린 replica 중 자동 선택 | container 를 직접 지정해야 함 |
| Use when | compose 로 관리하는 스택을 다룰 때 | 폴더·compose 파일과 무관하게 단발 접속할 때 |

아래 명령의 `$MONGO_INITDB_ROOT_USERNAME` 등은 현재 셸 환경변수이며, 셸에 없으면 값을 직접 적거나 `set -a; . ./docker-compose.env_example; set +a` 로 먼저 불러옵니다.

### `docker compose exec` 방식

  `docker compose` 는 기본적으로 **현재 폴더**의 compose 파일과 폴더명 기반 프로젝트를 쓰므로, 다른 폴더에서 실행하면 스택을 못 찾습니다. 이를 피하려고 `-f <compose 파일 경로>` 로 파일을 명시해 **어느 폴더에서나** 동작하게 합니다. 컨테이너는 compose 의 **service 이름** (`mongo`) 으로 가리킵니다.

  ```bash
  # (1) container status — STATUS 'Up (healthy)' means the healthcheck (mongosh ping) passed too.
  docker compose -f docker-compose.yml ps

  # (2) ping — '{ ok: 1 }' means it's healthy.
  docker compose -f docker-compose.yml exec mongo \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
    --quiet --eval 'db.adminCommand({ ping: 1 })'

  # (3) auth & DB list — if you log in with the root account and see the admin / config / local system DBs, auth is on.
  #     (yControl / yImprove are not visible until the first write — lazy creation.)
  docker compose -f docker-compose.yml exec mongo \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
    --quiet --eval 'show dbs'

  # (4) logs — check the cause when something goes wrong.
  docker compose -f docker-compose.yml logs mongo
  ```

### `docker exec` 방식

  compose 파일·폴더와 무관하게 **container 이름**으로 바로 접속합니다. container 이름은 `docker ps` 의 `NAMES` 열에서 확인합니다 (기본값은 `<project>-<service>-1` 형식, 예: `mongodb-mongo-1`).

  ```bash
  # (1) container status — list all containers and check mongo's STATUS.
  docker ps

  # (2) ping — '{ ok: 1 }' means it's healthy.
  docker exec mongodb-mongo-1 \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
    --quiet --eval 'db.adminCommand({ ping: 1 })'

  # (3) auth & DB list — if you see the admin / config / local system DBs, auth is on.
  docker exec mongodb-mongo-1 \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
    --quiet --eval 'show dbs'

  # (4) logs — check the cause when something goes wrong.
  docker logs mongodb-mongo-1

  # (5) interactive shell — enter the mongosh prompt and type commands like 'show dbs' directly.
  docker exec -it mongodb-mongo-1 \
    mongosh -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD"
  ```

  - `-it` 는 (5) 처럼 **대화형 셸** (`mongosh` 를 명령 없이 실행해 프롬프트로 진입) 을 쓸 때 필요합니다. `--eval` 로 한 번만 실행하는 (2)·(3) 에서는 없어도 됩니다.

  > 호스트에 `mongosh` 가 설치돼 있으면 컨테이너 밖에서도 `mongosh 'mongodb://<user>:<password>@localhost:27017/?authSource=admin'` 으로 접속해 확인할 수 있습니다. 비밀번호에 `!` 등 특수문자가 있으면 큰따옴표는 bash 가 history expansion (`event not found`) 을 일으킬 수 있으므로 작은따옴표로 감쌉니다.
