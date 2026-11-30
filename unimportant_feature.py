import requests
from exceptions import APIError


# A cosmetic feature I created just because I liked the idea for my own portfolio website.🤷🏻
def extract_fun_fact():
    try:
        request = requests.get("https://uselessfacts.jsph.pl/api/v2/facts/random?language=en",
                               timeout=5)
        status_code = request.status_code
        if status_code != 200:
            raise APIError(f"Fun fact API request failed with status code: {status_code}")

        data = request.json()
        fun_fact = data["text"]
        source = data["source"]
        source_url = data["source_url"]
        fun_fact_format = (f"{fun_fact}\n"
                           f"Source: {source}\n"
                           f"Source_url: {source_url}\n")
        return fun_fact_format

    except APIError:
        raise
    except Exception as e:
        raise APIError("Fun fact API request failed.") from e
