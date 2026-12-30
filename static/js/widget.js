// ============================================
// 우측 고정 위젯 - 식단표
// ============================================

(function () {
    'use strict';

    // ── 공통 유틸 ──────────────────────────────────────────────────────────

    function openModal(overlay) {
        overlay.classList.add('active');
        document.body.style.overflow = 'hidden';
    }

    function closeModal(overlay) {
        overlay.classList.remove('active');
        document.body.style.overflow = '';
    }

    function setupModal(openBtnId, overlayId, closeBtnId, onOpen) {
        const openBtn   = document.getElementById(openBtnId);
        const overlay   = document.getElementById(overlayId);
        const closeBtn  = document.getElementById(closeBtnId);
        if (!openBtn || !overlay || !closeBtn) return;

        openBtn.addEventListener('click', () => {
            openModal(overlay);
            if (onOpen) onOpen();
        });
        closeBtn.addEventListener('click', () => closeModal(overlay));
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) closeModal(overlay);
        });
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && overlay.classList.contains('active')) {
                closeModal(overlay);
            }
        });
    }

    // ── 식단표 로직 ──────────────────────────────────────────────────────────

    let _menuLoaded = false;

    async function loadAndRenderMenu() {
        const loading = document.getElementById('menuLoadingIndicator');
        const errorEl = document.getElementById('menuErrorMessage');
        const content = document.getElementById('menuContent');
        if (!loading || !errorEl || !content) return;

        loading.style.display = 'block';
        errorEl.style.display = 'none';
        content.style.display = 'none';

        try {
            const res = await fetch('/api/menu');
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const json = await res.json();
            if (!json.success) throw new Error(json.message || '식단표 로드 실패');

            const menuData = json.data;
            if (menuData.학생식당 && menuData.학생식당.기간) {
                const p = menuData.학생식당.기간;
                const weekEl = document.getElementById('menuWeekInfo');
                if (weekEl) weekEl.textContent = `${p.시작일} ~ ${p.종료일}`;
            }

            renderStudentMenu(menuData.학생식당);
            renderStaffMenu(menuData.교직원식당);

            loading.style.display = 'none';
            content.style.display = 'block';
            _menuLoaded = true;
        } catch (e) {
            console.error('식단표 로드 오류:', e);
            loading.style.display = 'none';
            errorEl.style.display = 'block';
            errorEl.textContent = `식단표를 불러오는데 실패했습니다. (${e.message})`;
        }
    }

    const DAY_ORDER = ['월', '화', '수', '목', '금'];

    // 오늘 요일에 해당하는 컬럼 인덱스 반환 (1=월 ~ 5=금, 주말이면 null)
    function getTodayColIdx() {
        const day = new Date().getDay(); // 0=일, 1=월, ..., 5=금, 6=토
        const map = { 1: 1, 2: 2, 3: 3, 4: 4, 5: 5 };
        return map[day] ?? null;
    }

    // 오늘 컬럼 셀에 is-today 클래스 추가
    function markTodayColumn(tableId) {
        const table = document.getElementById(tableId);
        if (!table) return;
        const col = getTodayColIdx();
        if (col === null) return; // 주말: 전체 표시
        table.querySelectorAll('thead tr th').forEach((th, i) => {
            if (i === col) th.classList.add('is-today');
        });
        table.querySelectorAll('tbody tr').forEach(row => {
            const tds = row.querySelectorAll('td');
            if (tds[col - 1]) tds[col - 1].classList.add('is-today');
        });
    }

    const STUDENT_MEAL_TYPES = [
        { type: '조식',      time: '07:30~09:00' },
        { type: '중식-한식', time: '11:30~13:30' },
        { type: '중식-일품', time: '11:30~13:30' },
        { type: '중식-plus', time: '11:30~13:30' },
        { type: '중식-분식', time: '11:30~13:30' },
        { type: '석식',      time: '17:30~18:30' }
    ];

    function renderStudentMenu(data) {
        const tbody = document.querySelector('#studentMenuTable tbody');
        if (!tbody || !data || !data.메뉴) return;
        tbody.innerHTML = '';

        STUDENT_MEAL_TYPES.forEach(meal => {
            const tr = document.createElement('tr');
            const th = document.createElement('th');
            th.innerHTML = `${meal.type}<br><small>${meal.time}</small>`;
            tr.appendChild(th);
            for (let i = 0; i < 5; i++) tr.appendChild(document.createElement('td'));
            tbody.appendChild(tr);
        });

        Object.entries(data.메뉴).forEach(([dateStr, dayMenus]) => {
            if (dateStr === '기간') return;
            const match = dateStr.match(/\(([월화수목금])\)/);
            if (!match) return;
            const dayIdx = DAY_ORDER.indexOf(match[1]);
            if (dayIdx === -1) return;
            STUDENT_MEAL_TYPES.forEach((meal, rowIdx) => {
                if (dayMenus[meal.type] && dayMenus[meal.type].메뉴) {
                    const cell = tbody.rows[rowIdx]?.cells[dayIdx + 1];
                    if (cell) {
                        cell.innerHTML = dayMenus[meal.type].메뉴
                            .filter(item => item !== 'kcal' && !/^\d+$/.test(item.trim()))
                            .map(item => {
                                const cleaned = item.replace(/\([0-9,\s]+\)/g, '').trim();
                                return `<span class="widget-menu-item">${cleaned}</span>`;
                            })
                            .join('');
                    }
                }
            });
        });
        markTodayColumn('studentMenuTable');
    }

    function renderStaffMenu(data) {
        const tbody = document.querySelector('#staffMenuTable tbody');
        if (!tbody || !data || !data.메뉴) return;
        tbody.innerHTML = `
            <tr>
                <th>중식<br><small>11:30~13:30</small></th>
                <td></td><td></td><td></td><td></td><td></td>
            </tr>`;

        Object.entries(data.메뉴).forEach(([dateStr, dayMenus]) => {
            if (dateStr === '기간') return;
            const match = dateStr.match(/\(([월화수목금])\)/);
            if (!match) return;
            const dayIdx = DAY_ORDER.indexOf(match[1]);
            if (dayIdx === -1) return;
            if (dayMenus.중식 && dayMenus.중식.메뉴) {
                const cell = tbody.rows[0]?.cells[dayIdx + 1];
                if (cell) {
                    cell.innerHTML = dayMenus.중식.메뉴
                        .filter(item => item !== 'kcal' && !/^\d+$/.test(item.trim()))
                        .map(item => {
                            const cleaned = item.replace(/\([0-9,\s]+\)/g, '').trim();
                            return `<span class="widget-menu-item">${cleaned}</span>`;
                        })
                        .join('');
                }
            }
        });
        markTodayColumn('staffMenuTable');
    }

    // ── 탭 전환 ───────────────────────────────────────────────────────────

    function initMenuTabs() {
        const tabs = document.querySelectorAll('.menu-tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                tabs.forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
                const target = tab.dataset.tab;
                document.getElementById('studentMenuContent').style.display = target === 'student' ? 'block' : 'none';
                document.getElementById('staffMenuContent').style.display   = target === 'staff'   ? 'block' : 'none';
            });
        });
    }

    // ── 전체화면 토글 ──────────────────────────────────────────────────────

    // 전체화면 아이콘 SVG 두 가지
    const ICON_EXPAND = `
        <polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/>
        <line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>
    `;
    const ICON_COMPRESS = `
        <polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/>
        <line x1="10" y1="14" x2="3" y2="21"/><line x1="21" y1="3" x2="14" y2="10"/>
    `;

    function initFullscreenToggle() {
        const btn     = document.getElementById('menuFullscreenBtn');
        const box     = document.getElementById('menuModalBox');
        const overlay = document.getElementById('menuModal');
        const iconEl  = document.getElementById('menuFullscreenIcon');
        if (!btn || !box) return;

        let isFullscreen = false;

        btn.addEventListener('click', () => {
            isFullscreen = !isFullscreen;
            box.classList.toggle('is-fullscreen', isFullscreen);
            // overlay의 padding을 직접 제어 (CSS :has() 미지원 브라우저 대비)
            overlay.style.padding = isFullscreen ? '0' : '';
            // 아이콘 교체
            iconEl.innerHTML = isFullscreen ? ICON_COMPRESS : ICON_EXPAND;
            btn.title = isFullscreen ? '창 크기로 보기' : '전체화면';
        });
    }

    // ── 초기화 ────────────────────────────────────────────────────────────

    document.addEventListener('DOMContentLoaded', () => {
        // 식단표 모달
        setupModal('widgetMenuBtn', 'menuModal', 'menuModalClose', () => {
            if (!_menuLoaded) loadAndRenderMenu();
        });

        // 식단표 모달 닫을 때 전체화면 해제
        const menuOverlay  = document.getElementById('menuModal');
        const menuCloseBtn = document.getElementById('menuModalClose');
        const menuBox      = document.getElementById('menuModalBox');
        function resetFullscreen() {
            if (!menuBox) return;
            menuBox.classList.remove('is-fullscreen');
            if (menuOverlay) menuOverlay.style.padding = '';
            const iconEl = document.getElementById('menuFullscreenIcon');
            if (iconEl) iconEl.innerHTML = ICON_EXPAND;
            const btn = document.getElementById('menuFullscreenBtn');
            if (btn) btn.title = '전체화면';
        }
        if (menuOverlay) menuOverlay.addEventListener('click', (e) => { if (e.target === menuOverlay) resetFullscreen(); });
        if (menuCloseBtn) menuCloseBtn.addEventListener('click', resetFullscreen);
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && menuOverlay && menuOverlay.classList.contains('active')) resetFullscreen();
        });

        // 모바일 전체/오늘 토글
        const menuViewToggle = document.getElementById('menuViewToggle');
        if (menuViewToggle) {
            menuViewToggle.addEventListener('click', () => {
                const isAll = menuViewToggle.classList.toggle('is-all');
                menuViewToggle.textContent = isAll ? '오늘' : '전체';
                ['studentMenuTable', 'staffMenuTable'].forEach(id => {
                    const t = document.getElementById(id);
                    if (t) t.classList.toggle('show-all', isAll);
                });
            });
        }

        initMenuTabs();
        initFullscreenToggle();

        // 모바일 위젯 접기/펼치기
        const collapseBtn = document.getElementById('widgetCollapseBtn');
        const sideWidget  = document.getElementById('sideWidget');
        if (collapseBtn && sideWidget) {
            // 모바일에서는 기본적으로 접힌 상태로 시작
            if (window.innerWidth <= 768) {
                sideWidget.classList.add('widget-collapsed');
            }

            collapseBtn.addEventListener('click', () => {
                sideWidget.classList.toggle('widget-collapsed');
                // 접을 때 열려있는 모달 닫기
                if (sideWidget.classList.contains('widget-collapsed')) {
                    document.querySelectorAll('.widget-modal-overlay.active').forEach(m => closeModal(m));
                }
            });
        }
    });
})();
