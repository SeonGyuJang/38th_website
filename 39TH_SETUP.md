# 39대 환경 만들기

38대 사이트와 데이터는 그대로 두고, 39대는 브랜치·DB·서버를 모두 따로 씁니다.

> **39대 코드에 38대 Supabase 키를 넣지 마세요.** 관리자 화면에서 수정한 내용이 38대 데이터에 저장됩니다.

## 1. 코드 받기

```bash
git clone -b 39th-flow https://github.com/SeonGyuJang/38th_website.git 39th_website
```

38대와 다른 폴더에 받아 두면 `.env`가 섞이지 않습니다.

## 2. 39대 Supabase 만들기

1. [Supabase](https://supabase.com/dashboard)에서 **New project**로 새 프로젝트를 만듭니다.
2. **SQL Editor**에 `supabase_schema.sql` 전체를 붙여넣고 실행합니다. 테이블 14개가 생깁니다.
3. **Storage**에서 이름이 `uploads`인 버킷을 만들고 **Public bucket**을 켭니다.

`seed_data.py`와 `seed_to_supabase.py`는 38대 데이터를 넣는 스크립트이므로 실행하지 마세요.

## 3. 키 입력

`.env.example`을 `.env`로 복사하고 새 프로젝트의 값을 넣습니다. `.env`는 Git에 올라가지 않습니다.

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
| `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | 39대 Supabase 값. 넣으면 미리보기 모드는 자동으로 꺼집니다 |

이 저장소는 공개 상태이므로 비밀번호를 코드나 문서에 적지 마세요.

## 7. 38대 사이트의 /39th 링크

38대 앱의 Config Vars에 `FLOW_39TH_URL`(39대 앱 주소)을 넣으면 `/39th`가 39대의 비밀번호 화면으로 연결됩니다. 값을 지우면 링크가 닫힙니다.
