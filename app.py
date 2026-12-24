"""연신내·구파발 지역 상점 지도. 실행: streamlit run app.py"""
import base64
import copy
import hmac
import html
import json
import math
from pathlib import Path
from urllib.parse import quote, urlsplit

import folium
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="연신내·구파발 지역 상점 지도", page_icon="📍", layout="wide")
ROOT = Path(__file__).resolve().parent
CATEGORIES = ["한식", "양식", "일식", "중식", "기타"]
TYPES = ["밥", "디저트"]
COLORS = {"한식": "red", "양식": "blue", "일식": "green", "중식": "orange", "기타": "purple"}
COLOR_TEXT = {"한식": "#c73c3c", "양식": "#2869bb", "일식": "#27864d", "중식": "#b76c12", "기타": "#8050a5"}
CENTER = [37.625, 126.921]
SEED = json.loads((ROOT / "shops.json").read_text(encoding="utf-8"))

def secret(name):
    try:
        return str(st.secrets.get(name, "")).strip()
    except FileNotFoundError:
        return ""

def configured():
    return all(secret(key) for key in ("GITHUB_REPO", "GITHUB_TOKEN", "GITHUB_BRANCH"))

def github_request(method, sha=None, rows=None):
    repo = secret("GITHUB_REPO")
    parts = repo.split("/")
    if len(parts) != 2 or not all(parts):
        raise ValueError("GITHUB_REPO는 사용자명/저장소명 형식이어야 합니다.")
    url = "https://api.github.com/repos/" + "/".join(quote(p, safe="") for p in parts) + "/contents/shops.json"
    headers = {"Authorization": "Bearer " + secret("GITHUB_TOKEN"),
               "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if method == "GET":
        response = requests.get(url, headers=headers, params={"ref": secret("GITHUB_BRANCH")}, timeout=15)
    else:
        body = {"message": "Update shop map data", "branch": secret("GITHUB_BRANCH"), "sha": sha,
                "content": base64.b64encode(json.dumps(rows, ensure_ascii=False, indent=2).encode("utf-8")).decode("ascii")}
        response = requests.put(url, headers=headers, json=body, timeout=20)
    if response.status_code in (409, 422):
        raise RuntimeError("저장소 데이터 충돌 또는 브랜치 설정 오류. 새로고침 후 다시 확인해 주세요.")
    if not response.ok:
        raise RuntimeError(f"GitHub 연결 실패 (HTTP {response.status_code}). 저장소, 브랜치, 토큰 권한을 확인하세요.")
    return response.json()

def validate(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("상점 데이터 형식이 잘못되었습니다.")
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or any(k not in row for k in ("id","name","category","types","address","lat","lon","exit","description")):
            raise ValueError("상점 항목이 누락되었습니다.")
        if not isinstance(row["id"], str) or row["id"] in ids:
            raise ValueError("상점 ID가 중복되었거나 잘못되었습니다.")
        ids.add(row["id"])
        if row["category"] not in CATEGORIES or not isinstance(row["types"], list) or not row["types"] or not set(row["types"]).issubset(TYPES):
            raise ValueError("상점 분류가 잘못되었습니다.")
        if not all(isinstance(row[k], str) for k in ("name","address","exit","description")):
            raise ValueError("상점 텍스트 형식이 잘못되었습니다.")
        if not (math.isfinite(row["lat"]) and math.isfinite(row["lon"]) and 37.55 <= row["lat"] <= 37.70 and 126.85 <= row["lon"] <= 127.0):
            raise ValueError("은평구 주변이 아닌 좌표가 있습니다.")
    return rows

def read_data():
    if not configured():
        return copy.deepcopy(SEED), None, "연결 설정 전: 초기 데이터 미리보기입니다. 관리자 저장은 GitHub 연결 후 가능합니다."
    try:
        payload = github_request("GET")
        rows = json.loads(base64.b64decode(payload["content"]).decode("utf-8"))
        return validate(rows), payload["sha"], ""
    except (requests.RequestException, RuntimeError, ValueError, KeyError, TypeError):
        return copy.deepcopy(SEED), None, "공유 데이터를 불러오지 못했습니다. 초기 데이터만 표시하며 저장은 중지됩니다."

def update_shop(rows, sha, shop_id, changes):
    if st.session_state.get("role") != "admin":
        raise PermissionError("관리자 로그인 필요")
    if not sha or not configured():
        raise RuntimeError("공유 저장소가 연결되지 않았습니다.")
    new_rows = copy.deepcopy(rows)
    for row in new_rows:
        if row["id"] == shop_id:
            row.update(changes)
            break
    else:
        raise ValueError("상점을 찾을 수 없습니다.")
    validate(new_rows)
    return github_request("PUT", sha=sha, rows=new_rows)

def reset_role():
    st.session_state.role = "home"
    st.session_state.pop("flash", None)

def esc(value):
    return html.escape(str(value), quote=True).replace("`", "&#96;").replace("$", "&#36;").replace(chr(92), "&#92;")

def make_map(rows):
    m = folium.Map(location=CENTER, zoom_start=13, tiles="OpenStreetMap", control_scale=True)
    for row in rows:
        name, category = esc(row["name"]), esc(row["category"])
        description = esc(row["description"] or "아직 관리자 설명이 등록되지 않았습니다.").replace("\n", "<br>")
        address, exit_text = esc(row["address"]), esc(row["exit"] or "출구 확인 필요")
        type_text = esc(" · ".join(row["types"]))
        map_query = quote(row["name"], safe="")
        detail_id = esc(row["id"])
        popup = f"""
        <div style="font-family:Arial,sans-serif;min-width:240px;max-width:310px;line-height:1.65;color:#172638">
          <div style="font-size:12px;color:{COLOR_TEXT[row['category']]};font-weight:700">{category} · {type_text}</div>
          <div style="font-size:19px;font-weight:700;margin:4px 0 8px">{name}</div>
          <div style="font-size:13px;white-space:normal;overflow-wrap:anywhere">{description}</div>
          <button type="button" data-shop="{detail_id}" onclick="window.showShop(this.dataset.shop)" style="display:block;margin-top:10px;background:#245b48;color:white;border:0;border-radius:7px;padding:9px 15px;cursor:pointer">자세히 보기</button>
          <hr style="border:0;border-top:1px solid #dbe3e9;margin:12px 0">
          <div style="font-size:12px;color:#607080">가까운 지하철 출구 (안내 기준)</div>
          <div style="font-size:14px;font-weight:700">{exit_text}</div>
          <div style="font-size:12px;margin-top:8px">{address}</div>
          <a style="display:inline-block;margin-top:8px;color:#1467aa" href="https://map.naver.com/p/search/{map_query}" target="_blank" rel="noopener">네이버 지도에서 확인</a>
        </div>"""
        folium.Marker([row["lat"], row["lon"]], tooltip=folium.Tooltip(name),
                      popup=folium.Popup(popup, max_width=340),
                      icon=folium.DivIcon(icon_size=(28,28), icon_anchor=(14,14), html=f'<div style="background:{COLOR_TEXT[row["category"]]};border:2px solid white;border-radius:50%;width:28px;height:28px;box-shadow:0 2px 5px #0005;color:white;text-align:center;line-height:24px;font-size:15px">●</div>')).add_to(m)
    if len(rows) > 1:
        m.fit_bounds([[r["lat"], r["lon"]] for r in rows], padding=(36, 36), max_zoom=15)
    elif len(rows) == 1:
        m.location = [rows[0]["lat"], rows[0]["lon"]]
        m.options["zoom"] = 16
    # Detail panel stays inside the map iframe, so no cross-frame messaging is needed.
    data = json.dumps({r["id"]: {k:r.get(k, "") for k in ("name","description","address","exit","category","photo_url","details")} for r in rows}, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    panel = """<style>#shop-detail{position:fixed;right:10px;top:10px;bottom:10px;width:min(340px,calc(100% - 20px));z-index:9999;background:white;color:#172638;padding:18px;border-radius:12px;box-shadow:0 4px 22px #0004;overflow:auto;box-sizing:border-box;font:15px/1.6 Arial,sans-serif}#shop-detail[hidden]{display:none}#shop-detail img{width:100%;max-height:230px;object-fit:cover;border-radius:8px}#shop-detail p{white-space:pre-wrap;overflow-wrap:anywhere}</style>
    <aside id="shop-detail" hidden aria-label="상점 상세 정보"><button type="button" onclick="this.parentElement.hidden=true" style="float:right;border:0;background:#eee;border-radius:6px;padding:8px;cursor:pointer">닫기 ×</button><h2 id="sd-name"></h2><p id="sd-cat"></p><img id="sd-photo" alt="매장 사진" hidden><p id="sd-placeholder"></p><p id="sd-desc"></p><p id="sd-more"></p><hr><p id="sd-exit"></p><p id="sd-address"></p><a id="sd-link" target="_blank" rel="noopener noreferrer">네이버 지도에서 확인</a></aside>
    <script>const shopDetails=__DATA__;window.showShop=function(id){const r=shopDetails[id];if(!r)return;const el=x=>document.getElementById(x);el('sd-name').textContent=r.name;el('sd-cat').textContent=r.category;el('sd-desc').textContent=r.description||'설명 미등록';el('sd-more').textContent=r.details||'';el('sd-exit').textContent='가까운 지하철 출구: '+(r.exit||'확인 필요');el('sd-address').textContent=r.address;el('sd-link').href='https://map.naver.com/p/search/'+encodeURIComponent(r.name);const img=el('sd-photo'),msg=el('sd-placeholder');img.hidden=true;img.removeAttribute('src');msg.textContent='등록된 매장 사진이 없습니다.';if(/^https:\/\//i.test(r.photo_url||'')){img.onload=()=>{img.hidden=false;msg.textContent=''};img.onerror=()=>{img.hidden=true;msg.textContent='사진을 불러올 수 없습니다.'};img.src=r.photo_url;}el('shop-detail').hidden=false;};</script>"""
    m.get_root().html.add_child(folium.Element(panel.replace("__DATA__", data)))
    return m

def toggle_filter(options, state_key, columns):
    if state_key not in st.session_state:
        st.session_state[state_key] = list(options)
    selected = st.session_state[state_key]
    cols = st.columns(columns)
    for i, option in enumerate(options):
        def toggle(value=option, key=state_key):
            current = st.session_state[key]
            st.session_state[key] = [v for v in current if v != value] if value in current else current + [value]
        key = f"filter_{state_key}_{i}"
        color = COLOR_TEXT.get(option, "#245b48")
        if option in selected:
            st.markdown(f"<style>.st-key-{key} button{{background:{color}!important;border-color:{color}!important;color:white!important}}.st-key-{key} button p{{color:white!important}}</style>", unsafe_allow_html=True)
        with cols[i % columns]:
            with st.container(key=key):
                st.button(option, key=key+"_button", type="primary" if option in selected else "secondary", use_container_width=True, on_click=toggle)
    return selected


def reset_filters():
    st.session_state.filter_categories = list(CATEGORIES)
    st.session_state.filter_types = list(TYPES)


def visitor_view(rows):
    with st.sidebar:
        st.header("음식점 검색")
        st.markdown("**음식 종류**")
        categories = toggle_filter(CATEGORIES, "filter_categories", 3)
        st.markdown("**밥 / 디저트**")
        types = toggle_filter(TYPES, "filter_types", 2)
        st.caption("색이 채워진 버튼은 선택 상태입니다. 다시 누르면 해제됩니다.")
        st.button("필터 초기화", on_click=reset_filters, use_container_width=True)
        st.divider()
        for cat in CATEGORIES:
            st.markdown(f'<span style="color:{COLOR_TEXT[cat]}">●</span> {cat}', unsafe_allow_html=True)
    visible = [r for r in rows if r["category"] in categories and set(r["types"]) & set(types)]
    st.subheader(f"상점 지도 · {len(visible)}곳")
    st.caption("마커를 누르면 관리자 설명과 가까운 지하철 출구 안내가 표시됩니다.")
    if not visible:
        st.info("선택한 조건에 맞는 음식점이 없습니다. 사이드바 조건을 변경해 주세요.")
    map_html = make_map(visible).get_root().render()
    if hasattr(st, "iframe"):
        st.iframe(map_html, height=585, alt="은평구 음식점 지도")
    else:
        components.html(map_html, height=585, scrolling=False)
    st.caption("지도는 건물·주소 기준 좌표입니다. 실제 상점 입구 및 출구는 방문 전 확인해 주세요.")
    with st.expander(f"검색 결과 목록 ({len(visible)}곳)"):
        for row in visible:
            st.markdown("**" + row["name"] + "**")
            st.caption(f'{row["category"]} · {" / ".join(row["types"])} · {row["address"]}')
            st.text(row["description"] or "설명 미등록")
            st.write("🚇 " + (row["exit"] or "출구 확인 필요"))
            st.divider()

def admin_view(rows, sha):
    st.subheader("상점 정보 관리")
    st.caption("상점을 선택하고 설명이나 지하철 출구 정보를 수정하세요. 저장하면 모든 방문자에게 반영됩니다.")
    selected = st.selectbox("수정할 상점", [r["id"] for r in rows],
                            format_func=lambda value: next(r["name"] for r in rows if r["id"] == value))
    row = next(r for r in rows if r["id"] == selected)
    # 저장소 버전별 폼을 분리하여 다른 관리자 수정과 섞이지 않도록 합니다.
    with st.form("edit_" + selected + "_" + (sha or "preview")):
        name = st.text_input("상점명", row["name"], max_chars=100)
        description = st.text_area("방문자에게 공개할 설명", row["description"], height=160, max_chars=2500)
        photo_url = st.text_input("매장 사진 URL (https:// 이미지 주소)", row.get("photo_url", ""), max_chars=1500)
        details = st.text_area("자세히 보기 추가 설명", row.get("details", ""), max_chars=5000)
        exit_text = st.text_input("가까운 지하철역 및 출구", row["exit"], max_chars=150)
        address = st.text_input("도로명주소", row["address"], max_chars=200)
        col1, col2 = st.columns(2)
        category = col1.selectbox("음식 종류", CATEGORIES, index=CATEGORIES.index(row["category"]))
        types = col2.multiselect("밥 / 디저트", TYPES, default=row["types"])
        col3, col4 = st.columns(2)
        lat = col3.number_input("위도", value=float(row["lat"]), format="%.7f", step=0.00001)
        lon = col4.number_input("경도", value=float(row["lon"]), format="%.7f", step=0.00001)
        submitted = st.form_submit_button("변경사항 저장", type="primary", disabled=not bool(sha))
    if submitted:
        try:
            if not name.strip() or not address.strip() or not types:
                raise ValueError("상점명, 주소, 밥/디저트 분류를 입력해 주세요.")
            if photo_url.strip() and (urlsplit(photo_url.strip()).scheme != "https" or not urlsplit(photo_url.strip()).hostname):
                raise ValueError("사진은 https:// 이미지 주소를 입력하세요.")
            update_shop(rows, sha, selected, {"name":name.strip(),"description":description.strip(),
                       "exit":exit_text.strip(),"address":address.strip(),"category":category,
                       "types":types,"lat":lat,"lon":lon,"photo_url":photo_url.strip(),"details":details.strip()})
            st.session_state.flash = "저장 완료! 방문자가 새로고침하면 변경된 정보가 표시됩니다."
            st.rerun()
        except (RuntimeError, ValueError, PermissionError) as exc:
            st.error(str(exc))
        except requests.RequestException:
            st.error("네트워크 오류로 저장하지 못했습니다. 잠시 후 다시 시도하세요.")
    if row.get("sources"):
        with st.expander("초기 위치 및 출구 참고 자료"):
            for source in row["sources"]:
                st.write(source)
    st.divider()
    st.subheader("현재 공개 지도 미리보기")
    visitor_view(rows)

st.markdown("""
<style>
.block-container{padding-top:2.1rem;max-width:1280px}
@media(max-width:768px){
[data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"]{position:fixed!important;top:76px!important;left:10px!important;z-index:100000!important;background:var(--background-color,#fff);border-radius:8px;box-shadow:0 2px 8px #0004}
.block-container{padding-top:5rem!important}
}
.st-key-home_visitor button{min-height:95px;font-size:1.4rem;background:#245b48!important;color:white!important}
.st-key-home_visitor button p{font-size:1.4rem;color:white!important}
</style>
""", unsafe_allow_html=True)
st.title("연신내·구파발 지역 상점 지도")
st.caption("은평구 음식점과 디저트 상점을 한눈에")
if "role" not in st.session_state:
    st.session_state.role = "home"
if st.session_state.role == "home":
    st.write("이용할 화면을 선택하세요.")
    with st.container(key="home_visitor"):
        if st.button("방문자 · 맛집 지도 바로 보기", type="primary", use_container_width=True):
            st.session_state.role = "visitor"
            st.rerun()
    st.caption("음식점을 검색하고 지도에서 정보를 확인하세요.")
    if st.button("관리자 로그인", type="secondary"):
        st.session_state.role = "login"
        st.rerun()
    st.stop()
if st.session_state.role == "login":
    if st.button("← 처음 화면", on_click=reset_role):
        st.rerun()
    st.subheader("관리자 로그인")
    password = secret("ADMIN_PASSWORD")
    if not password:
        st.warning("Streamlit Secrets에 ADMIN_PASSWORD를 설정해야 관리자 로그인이 가능합니다.")
    with st.form("login"):
        entered = st.text_input("비밀번호", type="password", max_chars=100)
        login = st.form_submit_button("로그인", type="primary", disabled=not bool(password))
    if login:
        if hmac.compare_digest(entered.encode("utf-8"), password.encode("utf-8")):
            st.session_state.role = "admin"
            st.rerun()
        else:
            st.error("비밀번호가 올바르지 않습니다.")
    st.stop()

with st.sidebar:
    st.button("로그아웃 / 처음 화면", on_click=reset_role, use_container_width=True)
    st.button("공유 데이터 새로고침", use_container_width=True)
rows, sha, error = read_data()
if error:
    st.warning(error)
if st.session_state.pop("flash", None):
    st.success("저장 완료! 방문자가 새로고침하면 변경된 정보가 표시됩니다.")
if st.session_state.role == "admin":
    admin_view(rows, sha)
else:
    visitor_view(rows)
