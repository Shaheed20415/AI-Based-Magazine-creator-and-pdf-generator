import requests
import json
import uuid
import time
import gzip
import brotli
import io
from telegraph import Telegraph


class TelegraphAPI:
    def __init__(self):
        self.shortname = "ʟɨɮsɨƈӼ"
        self.telegraph = Telegraph()

    def setup(self):
        try:
            self.telegraph.create_account(short_name=self.shortname)
        except Exception as e:
            print(f"Failed to setup Telegraph API: {e}")

    def post_to_telegraph(self, title, content):
        content = content.replace("\n", "<br>")
        try:
            response = self.telegraph.create_page(
                title=title,
                html_content=content,
                author_name="ʟɨɮsɨƈӼ",
                author_url="https://github.com/ufoptg/LibsicX"
            )
        except Exception:
            rnd_key = uuid.uuid4().hex[:8]
            title = f"{title}_{rnd_key}"
            response = self.telegraph.create_page(
                title=title,
                html_content=content,
                author_name="ʟɨɮsɨƈӼ",
                author_url="https://github.com/ufoptg/LibsicX"
            )
        return f"https://telegra.ph/{response['path']}"


TGraph = TelegraphAPI()
TGraph.setup()


def decompress_response(response):
    encoding = response.headers.get("Content-Encoding", "")
    if "gzip" in encoding:
        buf = io.BytesIO(response.content)
        with gzip.GzipFile(fileobj=buf) as f:
            return f.read().decode("utf-8")
    elif "br" in encoding:
        return brotli.decompress(response.content).decode("utf-8")
    return response.text


def isq(query, rnd_key):
    url = "https://explorer.globe.engineer/search/__data.json"
    rnd_key = str(rnd_key)

    params = {
        "qd": f'[{{"searchbox_query":"{query}","search_id":"{rnd_key}","index":0,"type":"initial_searchbox"}}]',
        "sid": rnd_key,
        "x-sveltekit-invalidated": "01",
    }

    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "*/*",
        "Accept-Encoding": "gzip, br",
        "Referer": "https://explorer.globe.engineer/",
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        content = decompress_response(response)
        data = json.loads(content)
        sid = data["nodes"][1]["data"][1]["sid"]
        return sid
    except Exception as e:
        print("Failed to retrieve SID.")
        print(f"Error: {e}")
        return None


def search_handler(question):
    query = question.strip()
    if not query:
        print("Enter a search query.")
        return

    rnd_key = uuid.uuid4()
    sid = isq(query, rnd_key)
    if not sid:
        return

    url = "https://explorer-search.fly.dev/submitSearch"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "text/event-stream",
        "Referer": "https://explorer.globe.engineer/",
    }

    params = {
        "queryData": f'[{{"searchbox_query":"{query}","search_id":"{sid}","index":0,"type":"initial_searchbox"}}]',
        "userid_auth": "undefined",
        "userid_local": "user_" + str(int(time.time() * 1000)),
        "model": "default",
        "search_id": sid,
    }

    try:
        response = requests.get(url, headers=headers, params=params, stream=True, timeout=20)
    except requests.exceptions.RequestException as e:
        print(f"Failed to fetch search results: {e}")
        return

    images = []
    details = []
    summary_parts = []

    for line in response.iter_lines(decode_unicode=True):
        if line.startswith("data: "):
            try:
                data = json.loads(line[6:])
                if data.get("type") == "top_answer_chunk":
                    summary_parts.append(data["data"])
                elif data.get("type") == "line" and data["data"].get("isLeaf", False):
                    details.append({"Detail": data["data"]["line"]})
                elif data.get("type") == "image":
                    img_q = data.get("data", {}).get("images", [{}])[0].get("imageSearchQuery", "")
                    img_list = data.get("data", {}).get("images", [])
                    images.append({
                        "Images related to": img_q,
                        "Images": [{"Image URL": img["imageUrl"], "Link": img["link"]} for img in img_list]
                    })
            except:
                continue

    final_summary = " ".join(summary_parts).strip() or "No summary available."
    result_html = f"<p><b>Summary:</b> {final_summary}</p>"

    for d in details:
        result_html += f"<p><b>Detail:</b> {d['Detail']}</p>"

    for img in images:
        result_html += f"<p><b>Images related to:</b> {img['Images related to']}</p>"
        for i in img["Images"]:
            result_html += f'<p><img src="{i["Image URL"]}" style="max-width:100%;"><br>'
            result_html += f'<a href="{i["Link"]}" target="_blank">View Source</a></p>'

    link = TGraph.post_to_telegraph(f"Search Results for {query}", result_html)
    print(f"✅ Your Telegraph link: {link}")


if __name__ == "__main__":
    user_query = input("Enter your search query: ")
    search_handler(user_query)
