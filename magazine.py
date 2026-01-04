import requests
import json
import uuid
import gzip
import brotli # type: ignore
import io
from telegraph import Telegraph


class TelegraphAPI:
    def __init__(self) -> None:
        self.shortname: str = "ʟɨɮsɨƈӼ"
        self.telegraph: Telegraph = Telegraph()

    def setup(self):
        try:
            self.telegraph.create_account(short_name=self.shortname)
        except Exception as e:
            print(f"Failed to setup Telegraph API: {e}")

    def post_to_telegraph(
        self,
        title: str,
        content: str,
        author: str = "[ ʟɨɮsɨƈӼ ]",
        url: str = "https://github.com/ufoptg/LibsicX"
    ) -> str:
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
        "sec-ch-ua-platform": '"Android"',
        "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36",
        "sec-ch-ua": '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"',
        "sec-ch-ua-mobile": "?1",
        "Accept": "*/*",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Dest": "empty",
        "Referer": "https://explorer.globe.engineer/",
        "Accept-Encoding": "gzip, deflate, br",
        "Accept-Language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    try:
        response = requests.get(url, headers=headers, params=params)

        if response.status_code != 200:
            print("Failed to connect to the API.")
            return None

        encoding = response.headers.get("Content-Encoding", "")
        print("Encoding:", encoding)

        if "br" in encoding:
            print("Decompressing Brotli response...")
            decompressed_data = brotli.decompress(response.content).decode('utf-8')
            data = json.loads(decompressed_data)
        elif "gzip" in encoding:
            print("Decompressing GZIP response...")
            buf = io.BytesIO(response.content)
            with gzip.GzipFile(fileobj=buf) as f:
                decompressed_data = f.read().decode('utf-8')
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


# The rest of your code (search_handler and __main__) remains unchanged.
