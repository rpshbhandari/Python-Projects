import requests
import config

if __name__ == "__main__":
    res = requests.get(
        config.BASE_URL + config.PATH,
        auth=(config.USER, config.PASSWORD),
        params=config.PARAM,
        timeout=30,
    )
    res.raise_for_status()
    print(res.json())
