"""
임기 교체용 Supabase 초기화 스크립트

지난 임기의 데이터를 백업한 뒤 비웁니다. 기본은 '미리보기'이며 아무것도 지우지 않습니다.

    python reset_for_new_term.py              # 무엇이 지워지는지 개수만 확인
    python reset_for_new_term.py --execute    # 백업 후 실제 삭제 (확인 문구 입력 필요)

남기는 것: admins, app_settings(예전 버스·프로그램 설정 키 제외),
           admin_notification_emails, regulations(회칙)와 회칙 첨부파일

.env에 SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY가 있는 내 컴퓨터에서 실행하세요.
백업은 backups/ 폴더에 저장되며 개인정보가 들어 있으므로 Git에 올리지 마세요.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from urllib.parse import unquote, urlsplit

BUCKET = 'uploads'
PAGE = 1000

# 자식 테이블을 부모보다 먼저 비운다 (외래 키)
CLEAR_TABLES = [
    'promise_progress', 'promises',
    'archive_images', 'archives',
    'schedules', 'meeting_minutes', 'organizations', 'banners',
    'meeting_room_bookings', 'inquiries',
    # 39대부터 쓰지 않는 기능
    'bus_bookings', 'bus_trips', 'programs', 'history_logs',
]
KEEP_TABLES = ['admins', 'app_settings', 'admin_notification_emails', 'regulations']
STALE_SETTINGS = ['bus_booking_open', 'page_open_programs']


def is_missing_table(error):
    """테이블 자체가 없는 경우만 True. 권한·네트워크 오류는 숨기지 않는다."""
    return getattr(error, 'code', None) in ('42P01', 'PGRST205')


def fetch_all(client, table):
    """테이블의 모든 행. 테이블이 없으면 None."""
    key = 'key' if table == 'app_settings' else 'id'
    rows = []
    while True:
        try:
            page = (client.table(table).select('*').order(key)
                    .range(len(rows), len(rows) + PAGE - 1).execute().data)
        except Exception as error:
            if is_missing_table(error):
                return None
            raise
        # 서버의 최대 행 수가 PAGE보다 작을 수 있으므로 빈 페이지가 나올 때까지 읽는다
        if not page:
            return rows
        rows.extend(page)


def list_files(bucket, folder=''):
    """버킷의 모든 파일 경로 (하위 폴더 포함)"""
    paths, offset = [], 0
    while True:
        items = bucket.list(folder, {'limit': PAGE, 'offset': offset,
                                     'sortBy': {'column': 'name', 'order': 'asc'}})
        if not items:
            return paths
        for item in items:
            path = f"{folder}/{item['name']}" if folder else item['name']
            if item.get('id') is None:  # 폴더는 id가 없다
                paths.extend(list_files(bucket, path))
            else:
                paths.append(path)
        offset += len(items)


def regulation_paths(rows):
    """회칙 행이 가리키는 스토리지 경로 (regulations/ 밖에 있어도 보존)"""
    marker = f'/{BUCKET}/'
    paths = set()
    for row in rows or []:
        for value in (row.get('file_url'), row.get('pdf_filename')):
            if value and marker in value:
                paths.add(unquote(urlsplit(value).path.split(marker, 1)[1]))
    return paths


def backup(bucket, tables, files):
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backups',
                        datetime.now().strftime('%Y%m%d_%H%M%S'))
    os.makedirs(root)
    for name, rows in tables.items():
        if rows is not None:
            with open(os.path.join(root, f'{name}.json'), 'w', encoding='utf-8') as f:
                json.dump(rows, f, ensure_ascii=False, indent=2, default=str)
    storage_root = os.path.realpath(os.path.join(root, 'storage'))
    for i, path in enumerate(files, 1):
        target = os.path.realpath(os.path.join(storage_root, path))
        if not target.startswith(storage_root + os.sep):
            raise RuntimeError(f'잘못된 파일 경로: {path}')
        os.makedirs(os.path.dirname(target), exist_ok=True)
        data = bucket.download(path)
        with open(target, 'wb') as f:
            f.write(data)
        print(f'\r  파일 백업 {i}/{len(files)}', end='', flush=True)
    if files:
        print()
    return root


def main():
    parser = argparse.ArgumentParser(description='임기 교체용 Supabase 초기화')
    parser.add_argument('--execute', action='store_true', help='백업 후 실제로 삭제')
    args = parser.parse_args()

    if args.execute and os.environ.get('DYNO'):
        sys.exit('Heroku에서는 백업 파일이 사라집니다. 내 컴퓨터에서 실행하세요.')

    from database import get_supabase_admin_client
    client = get_supabase_admin_client()
    bucket = client.storage.from_(BUCKET)

    print(f"대상: {os.environ.get('SUPABASE_URL')}\n")
    tables = {name: fetch_all(client, name) for name in CLEAR_TABLES + KEEP_TABLES}
    keep_files = regulation_paths(tables['regulations'])
    files = list_files(bucket)
    remove_files = [p for p in files if not p.startswith('regulations/') and p not in keep_files]

    print('[삭제]')
    for name in CLEAR_TABLES:
        rows = tables[name]
        print(f"  {name:<28}{'테이블 없음' if rows is None else f'{len(rows)}건'}")
    print(f"  {'첨부파일':<26}{len(remove_files)}개")
    print('[유지]')
    for name in KEEP_TABLES:
        rows = tables[name]
        print(f"  {name:<28}{'테이블 없음' if rows is None else f'{len(rows)}건'}")
    print(f"  {'회칙 첨부파일':<24}{len(files) - len(remove_files)}개")

    today = datetime.now().strftime('%Y-%m-%d')
    upcoming = sum(1 for b in tables['meeting_room_bookings'] or []
                   if str(b['booking_date']) >= today and b['status'] in ('pending', 'approved'))
    if upcoming:
        print(f'\n주의: 오늘 이후의 회의실 예약 {upcoming}건도 함께 지워집니다.')

    if not args.execute:
        print('\n미리보기입니다. 아무것도 지우지 않았습니다. 실제 삭제: --execute')
        return

    if input("\n되돌릴 수 없습니다. 계속하려면 '초기화'를 입력하세요: ").strip() != '초기화':
        sys.exit('취소했습니다.')

    print('\n백업 중...')
    print(f'  저장 위치: {backup(bucket, tables, remove_files)}')

    print('삭제 중...')
    for name in CLEAR_TABLES:
        if tables[name]:
            # 백업한 행까지만 지운다 (실행 도중 새로 들어온 신청은 남긴다)
            client.table(name).delete().lte('id', max(r['id'] for r in tables[name])).execute()
    client.table('app_settings').delete().in_('key', STALE_SETTINGS).execute()
    for i in range(0, len(remove_files), 100):
        bucket.remove(remove_files[i:i + 100])

    left = {}
    for name in CLEAR_TABLES:
        rows = fetch_all(client, name)
        if rows:
            left[name] = len(rows)
    left_files = set(list_files(bucket)) & set(remove_files)
    if left or left_files:
        sys.exit(f'남은 데이터가 있습니다: {left}, 파일 {len(left_files)}개')
    print('완료했습니다.')


if __name__ == '__main__':
    main()
