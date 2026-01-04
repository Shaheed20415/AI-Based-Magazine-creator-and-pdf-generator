import requests
import json
import uuid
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

    def post_to_telegraph(self, title, content, author="[ ʟɨɮsɨƈӼ ]", url="https://github.com/ufoptg/LibsicX"):
        content = content.replace("\n", "<br>")
        try:
            response = self.telegraph.create_page(
                title=title,
                html_content=content,
                author_name=author,
                author_url=url,
            )
        except Exception as e:
            print(f"Failed to create page: {e}")
            rnd_key = uuid.uuid4().hex[:8]
            title = f"{title}_{rnd_key}"
            response = self.telegraph.create_page(
                title=title,
                html_content=content,
                author_name=author,
                author_url=url,
            )
        return f"https://telegra.ph/{response['path']}"


TGraph = TelegraphAPI()
TGraph.setup()


def isq(query, rnd_key):
    url = "https://explorer.globe.engineer/search/__data.json"
    rnd_key = str(rnd_key)
    params = {
        "qd": f'[{{"searchbox_query":"{query}","search_id":"{rnd_key}","index":0,"type":"initial_searchbox","clicked_category":null,"staged_image":null,"location":null}}]',
        "sid": rnd_key,
        "x-sveltekit-invalidated": "01",
    }

    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36",
        "Accept": "*/*",
        "Referer": "https://explorer.globe.engineer/",
        "Accept-Encoding": "gzip, deflate, br",
        "Accept-Language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code != 200:
            print("Failed to connect to the API.")
            return None

        encoding = response.headers.get("Content-Encoding")
        raw_data = response.content

        if encoding == "br":
            decompressed_data = brotli.decompress(raw_data).decode("utf-8")
            data = json.loads(decompressed_data)
        elif encoding == "gzip":
            import gzip
            buf = io.BytesIO(raw_data)
            with gzip.GzipFile(fileobj=buf) as f:
                decompressed_data = f.read().decode("utf-8")
                data = json.loads(decompressed_data)
        else:
            data = response.json()

        sid = data["nodes"][1]["data"][1]["sid"]
        return sid if sid else None

    except json.JSONDecodeError:
        print("Failed to decode JSON response.")
        print("RAW RESPONSE:", response.text)
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def search_handler(question):
    query = question
    if not query:
        print("Please provide a search term.")
        return
    else:
        rnd_key = uuid.uuid4()

    sid = isq(query, rnd_key)

    if not sid:
        print("Failed to retrieve SID.")
        return

    url = "https://explorer-search.fly.dev/submitSearch"
    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36",
        "Accept": "text/event-stream",
        "Referer": "https://explorer.globe.engineer/",
        "Accept-Encoding": "gzip, deflate, br",
    }

    params = {
        "queryData": f'[{{"searchbox_query":"{query}","search_id":"{sid}","index":0,"type":"initial_searchbox","clicked_category":null,"staged_image":null,"location":null}}]',
        "userid_auth": "undefined",
        "userid_local": "user_1731353625970_vp09l32rl",
        "model": "default",
        "search_id": f"{sid}",
    }

    try:
        response = requests.get(url, headers=headers, params=params, stream=True, timeout=15)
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
                    image_info = {}
                    if sid:
                        image_info["Images related to"] = data.get("data", {}).get("images", [{}])[0].get("imageSearchQuery", "Not Found")

                    if "images" in data["data"]:
                        image_info["Images"] = [
                            {"Image URL": image['imageUrl'], "Link": image['link']}
                            for image in data["data"]["images"]
                        ]
                    else:
                        image_info["Images"] = []

                    details.append(image_info)

            except json.JSONDecodeError:
                continue

    final_summary = " ".join(summary_parts).strip() if summary_parts else "No summary available."

    response_data = {
        "Summary": final_summary,
        "Details": details
    }

    html_content = f"<p><b>Summary:</b> {response_data['Summary']}</p>"
    for item in response_data['Details']:
        if "Detail" in item:
            html_content += f"<p><b>Detail:</b> {item['Detail']}</p>"
        if "Images related to" in item:
            html_content += f"<p><b>Images related to:</b> {item['Images related to']}</p>"
            for image in item["Images"]:
                html_content += f'<p><img src="{image["Image URL"]}" alt="Image" style="max-width:100%; margin-bottom:10px;"><br>'
                html_content += f'<a href="{image["Link"]}" target="_blank">View Source</a></p>'

    telegraph_url = TGraph.post_to_telegraph(
        title=f"Search Results for {query}", content=html_content
    )
    print(f"Here is your Telegraph page: {telegraph_url}")


if __name__ == "__main__":
    query = input("Enter your search query: ")
    search_handler(query)
