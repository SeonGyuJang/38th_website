"""
비공개 미리보기용 비밀번호 잠금

환경 변수 SITE_PASSWORD가 있으면 모든 페이지가 비밀번호 화면 뒤로 숨는다.
정식 공개할 때는 SITE_PASSWORD를 지우면 된다. 비밀번호는 코드에 적지 않는다.
"""
import hashlib
import hmac
import os
import time

from flask import jsonify, redirect, render_template, request, session, url_for

MAX_FAILURES = 5
LOCK_SECONDS = 10 * 60
_failures = {}  # IP -> 최근 실패 시각 목록 (워커별로 따로 센다)


def _client_ip():
    # Heroku 라우터는 실제 접속 IP를 X-Forwarded-For의 맨 뒤에 붙인다
    forwarded = request.headers.get('X-Forwarded-For', '')
    return forwarded.split(',')[-1].strip() or request.remote_addr


def _recent_failures(ip):
    since = time.time() - LOCK_SECONDS
    for key in [k for k, times in _failures.items() if times[-1] < since]:
        _failures.pop(key, None)
    return [t for t in _failures.get(ip, []) if t >= since]


def _safe_next(target):
    """같은 사이트의 경로만 허용"""
    if target and target.startswith('/') and not target.startswith('//') and '\\' not in target \
            and target.isprintable():
        return target
    return url_for('index')


def init_site_gate(app):
    password = os.environ.get('SITE_PASSWORD')
    if not password:
        return
    if not os.environ.get('SECRET_KEY'):
        # 저장소에 공개된 기본 키로는 통과 쿠키를 위조할 수 있다
        raise RuntimeError('SITE_PASSWORD를 쓰려면 SECRET_KEY 환경 변수가 필요합니다.')

    # 비밀번호를 바꾸면 이전에 통과한 사람도 다시 입력해야 한다
    token = hmac.new(app.config['SECRET_KEY'].encode(), password.encode(), hashlib.sha256).hexdigest()
    app.config.update(SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=bool(os.environ.get('DYNO')))

    @app.before_request
    def require_site_password():
        if request.endpoint in ('site_gate', 'static'):
            return None
        if hmac.compare_digest(str(session.get('site_gate', '')), token):
            return None
        if request.path.startswith('/api/'):
            return jsonify({'success': False, 'message': '비밀번호를 먼저 입력해 주세요.'}), 401
        target = request.full_path.rstrip('?') if request.method == 'GET' else '/'
        return redirect(url_for('site_gate', next=target))

    @app.after_request
    def hide_from_search(response):
        response.headers['X-Robots-Tag'] = 'noindex, nofollow'
        if response.mimetype == 'text/html':
            response.headers['Cache-Control'] = 'private, no-store'
        return response

    @app.route('/enter', methods=['GET', 'POST'])
    def site_gate():
        target = _safe_next(request.values.get('next'))
        error, status = None, 200
        if request.method == 'POST':
            ip = _client_ip()
            recent = _recent_failures(ip)
            if len(recent) >= MAX_FAILURES:
                error, status = '여러 번 틀려서 잠시 잠겼습니다. 10분 뒤에 다시 입력해 주세요.', 429
            elif hmac.compare_digest(request.form.get('password', '').encode(), password.encode()):
                _failures.pop(ip, None)
                session.permanent = True
                session['site_gate'] = token
                return redirect(target)
            else:
                _failures[ip] = recent + [time.time()]
                error, status = '비밀번호가 맞지 않습니다.', 401
        return render_template('site_gate.html', target=target, error=error), status
