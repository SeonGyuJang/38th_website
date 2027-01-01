# 39대 환경

38대와 브랜치·Heroku 앱은 따로 쓰고, **Supabase는 같은 프로젝트를 함께 씁니다.**
38대 데이터는 2027년 1월에 비웠고 관리자 계정, 사이트 설정, 알림 메일 수신자, 회칙은 이어받았습니다.

> 39대 관리자 화면에서 등록한 내용은 38대 사이트에도 나옵니다. 38대 사이트는 점검 모드로 두세요.

## 1. 코드 받기

```bash
git clone -b 39th-flow https://github.com/SeonGyuJang/38th_website.git 39th_website
```

38대와 다른 폴더에 받아 두면 `.env`가 섞이지 않습니다.

## 2. Supabase

기존 프로젝트를 그대로 쓰므로 새로 만들 것이 없습니다. 다른 프로젝트로 옮길 때만 `supabase_schema.sql`을 실행하고 Public 버킷 `uploads`를 만드세요.

`seed_data.py`와 `seed_to_supabase.py`는 데이터를 지우고 38대 내용을 다시 넣으므로 실행하지 마세요.

## 3. 키 입력

`.env.example`을 `.env`로 복사하고 Supabase 프로젝트의 값을 넣습니다. `.env`는 Git에 올라가지 않습니다.

`SECRET_KEY`는 아래 명령으로 새로 만듭니다.

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 4. 관리자 계정

아래 명령이 출력하는 SQL에서 아이디와 이름을 바꿔 SQL Editor에서 실행합니다. 최고 관리자는 `is_super_admin`을 `true`로 둡니다.

```bash
python create_admin.py generate <비밀번호>
```

## 5. 실행

```bash
pip install -r requirements.txt
```

```bash
python app.py
```

로그인한 뒤 **사이트 설정**에서 알림 메일 수신자를 등록하고, **회칙 관리**에서 회칙 PDF를 올립니다.

## 6. 배포

Heroku에 39대용 앱을 새로 만들고 `39th-flow` 브랜치를 배포합니다. Config Vars는 아래와 같습니다.

| 이름 | 값 |
|---|---|
| `SECRET_KEY` | 새로 만든 값 (필수) |
| `SITE_PASSWORD` | 공개 전 비밀번호. 지우면 누구나 볼 수 있게 됩니다 |
| `PREVIEW_WITHOUT_DB` | Supabase를 만들기 전에만 `true`. 빈 화면으로 뜨고 저장은 막힙니다 |
| `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Supabase 값. 넣으면 미리보기 모드는 자동으로 꺼집니다 |

이 저장소는 공개 상태이므로 비밀번호를 코드나 문서에 적지 마세요.

## 7. 38대 사이트의 /39th 링크

38대 앱의 Config Vars에 `FLOW_39TH_URL`(39대 앱 주소)을 넣으면 `/39th`가 39대의 비밀번호 화면으로 연결됩니다. 값을 지우면 링크가 닫힙니다.
