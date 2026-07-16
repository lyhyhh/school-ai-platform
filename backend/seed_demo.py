"""演示数据填充脚本 — 使用 urllib 避免 httpx 兼容问题"""

import json
import urllib.request
from datetime import date, timedelta

API = "http://127.0.0.1:8000/api/v1"


def api(method: str, path: str, data: dict = None):
    url = f"{API}{path}"
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"  HTTP {e.code}: {e.read().decode()[:200]}")
        raise


def main():
    print("=== 填充演示数据 ===")

    # 1. 通告（不同状态）
    print("\n[通告] 创建演示通告...")
    r = api("POST", "/wendy/notices", {
        "title": "2025-2026學年下學期期末考試安排",
        "content_zh": "致各位家長：\n\n本校將於2026年7月20日（星期一）至7月24日（星期五）舉行下學期期末考試，現將有關安排通知如下：\n\n一、考試日期：2026年7月20日至7月24日\n二、考試時間：上午8:30至下午4:30\n三、考試科目：中文、英文、數學、通識教育及選修科目\n四、注意事項：1. 請貴子弟每天攜帶學生證及准考證應考 2. 考生須於開考前15分鐘到達試場 3. 缺席考試者須提交醫生證明\n\n請家長督促貴子弟認真備考，並確保充足休息。\n\n此致\n貴家長\n\n校長\n陳志強\n\n培英中學校務處\n2026年7月10日",
        "template_id": 1, "category": "考试安排"
    })
    nid1 = r["data"]["id"]
    api("POST", f"/wendy/notices/{nid1}/submit")
    api("POST", f"/wendy/notices/{nid1}/approve", {"action":"approve","role":"reviewer","approver":"李主任"})
    api("POST", f"/wendy/notices/{nid1}/approve", {"action":"approve","role":"principal","approver":"陳校長"})
    api("POST", f"/wendy/notices/{nid1}/send")
    print(f"  通告 #{nid1}: 期末考試安排 (已發送)")

    r = api("POST", "/wendy/notices", {
        "title": "2026年暑期夏令營報名通知",
        "content_zh": "致各位家長：\n\n為豐富學生的暑期生活，本校將舉辦2026年暑期夏令營，現將有關事宜通知如下：\n\n一、活動日期：2026年8月1日至8月15日\n二、活動地點：香港青年協會賽馬會戶外訓練營\n三、活動內容：領袖訓練、團隊合作、戶外探險、STEM工作坊\n四、費用：HK$3,500（包括交通、住宿、膳食及保險）\n五、截止報名日期：2026年7月25日\n\n有興趣參加的同學請向班主任索取報名表。\n\n此致\n貴家長\n\n校長\n陳志強\n\n培英中學校務處\n2026年7月12日",
        "template_id": 6, "category": "其他"
    })
    nid2 = r["data"]["id"]
    api("POST", f"/wendy/notices/{nid2}/submit")
    api("POST", f"/wendy/notices/{nid2}/approve", {"action":"approve","role":"reviewer","approver":"李主任"})
    print(f"  通告 #{nid2}: 暑期夏令營報名 (待校長審批)")

    r = api("POST", "/wendy/notices", {
        "title": "中三選科家長會",
        "content_zh": "致中三級家長：\n\n為讓家長了解高中選科安排，本校將於2026年7月18日舉辦中三選科家長會，詳情如下：\n\n日期：2026年7月18日（星期六）\n時間：下午2:30 - 4:30\n地點：本校禮堂\n\n屆時將由校長、教務主任及升學輔導老師講解選科流程及注意事項。\n\n敬請準時出席。\n\n此致\n貴家長\n\n校長\n陳志強\n\n培英中學校務處\n2026年7月8日",
        "template_id": 3, "category": "家长会"
    })
    nid3 = r["data"]["id"]
    print(f"  通告 #{nid3}: 中三選科家長會 (草稿)")

    # 2. 代课数据
    print("\n[代課] 添加演示數據...")
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    r = api("GET", "/wendy/teachers")
    teachers = r["data"]
    print(f"  已有 {len(teachers)} 位教師")

    # 今日匹配
    r = api("POST", "/wendy/substitute/match", {"date": today})
    matches = r["data"]
    print(f"  今日代課匹配: {len(matches)} 個缺勤課節")

    # 明日也加一条请假
    if len(teachers) >= 4:
        tid = teachers[3]["id"]
        api("POST", "/wendy/leaves", {
            "teacher_id": tid, "start_date": tomorrow, "end_date": tomorrow, "reason": "公假"
        })
        r = api("POST", "/wendy/substitute/match", {"date": tomorrow})
        print(f"  明日代課匹配: {len(r['data'])} 個缺勤課節")

    # 3. 统计
    print("\n=== 演示數據摘要 ===")
    r = api("GET", "/wendy/notices")
    notices = r["data"]
    stmap = {"draft":"草稿","pending_review":"待上級","pending_principal":"待校長","approved":"已通過","sent":"已發送"}
    print(f"  通告: {len(notices)} 份")
    for n in notices:
        print(f"    #{n['id']} {n['title'][:25]} [{stmap.get(n['status'], n['status'])}]")

    r = api("GET", f"/wendy/substitute/arrangements?date={today}")
    print(f"  今日代課: {len(r['data'])} 條待處理")
    r = api("GET", "/wendy/teachers")
    print(f"  教師: {len(r['data'])} 人")
    r = api("GET", "/wendy/timetable")
    print(f"  課表: {len(r['data'])} 條")
    r = api("GET", "/wendy/leaves")
    print(f"  請假: {len(r['data'])} 條")

    print("\n✅ 演示數據已準備就緒！快去測試吧！")


if __name__ == "__main__":
    main()
