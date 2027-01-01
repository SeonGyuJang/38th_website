"""
39대 Supabase를 만들기 전에 화면만 볼 때 쓰는 빈 DB

PREVIEW_WITHOUT_DB=true 이고 SUPABASE_URL이 없을 때만 쓰인다.
조회는 항상 빈 결과를 주고, 저장은 막는다.
"""
from types import SimpleNamespace

from flask import flash, jsonify, redirect, request

MESSAGE = '아직 데이터베이스가 연결되지 않은 미리보기라서 저장할 수 없습니다.'


class _EmptyQuery:
    def _same(self, *args, **kwargs):
        return self

    select = eq = neq = gte = lte = in_ = ilike = order = limit = _same

    def _blocked(self, *args, **kwargs):
        raise RuntimeError(MESSAGE)

    insert = update = delete = _blocked

    def execute(self):
        return SimpleNamespace(data=[], count=0)


class EmptyClient:
    def table(self, name):
        return _EmptyQuery()


def block_writes(app):
    @app.before_request
    def reject_writes():
        if request.method in ('GET', 'HEAD', 'OPTIONS') or request.endpoint == 'site_gate':
            return None
        if request.path.startswith('/api/'):
            return jsonify({'success': False, 'message': MESSAGE}), 503
        flash(MESSAGE, 'error')
        return redirect(request.path if request.path in ('/admin/login', '/meeting-room', '/meeting-room/cancel') else '/')
