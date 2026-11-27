import json
import logging
from ipaddress import ip_address

import requests
from lxml import html

logger = logging.getLogger(__name__)
filename = 'proxylist.jdproxies'
user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' \
             '(KHTML, like Gecko) Chrome/78.0.3904.108 Safari/537.36'


def create_proxy_record(address, port, proxy_type):
    return {
        "proxy": {
            "username": None,
            "password": None,
            "port": port,
            "address": address,
            "type": proxy_type,
            "preferNativeImplementation": False,
            "resolveHostName": False,
            "connectMethodPreferred": False,
        },
        "rangeRequestsSupported": True,
        "filter": None,
        "pac": False,
        "reconnectSupported": False,
        "enabled": True,
    }


def get_proxies_from_socks_proxy_net():
    logger.info("Downloading the proxy list from socks-proxy.net...")
    response = requests.get(
        'https://socks-proxy.net/', headers={'User-Agent': user_agent}, timeout=20
    )
    response.raise_for_status()
    logger.info("Reading the SOCKS proxy table...")
    page = html.fromstring(response.content)
    for table in page.iter("table"):
        headers = [cell.text_content().strip().lower() for cell in table.findall("./thead/tr/th")]
        if "ip:port" in headers and "socks version" in headers:
            endpoint_column = headers.index("ip:port")
            version_column = headers.index("socks version")
            break
    else:
        raise RuntimeError("SOCKS proxy table not found")

    proxy_list = []
    for row in table.findall("./tbody/tr"):
        cells = row.findall("td")
        if len(cells) <= max(endpoint_column, version_column):
            continue

        endpoint = cells[endpoint_column].text_content().strip()
        proxy_type = cells[version_column].text_content().strip().upper()
        address, _, port_text = endpoint.rpartition(":")
        if address.startswith("[") and address.endswith("]"):
            address = address[1:-1]
        try:
            ip_address(address)
            port = int(port_text)
        except ValueError:
            continue

        if proxy_type in {"SOCKS4", "SOCKS5"} and 1 <= port <= 65535:
            proxy_list.append(create_proxy_record(address, port, proxy_type))

    if not proxy_list:
        raise RuntimeError("SOCKS proxy table contains no valid entries")
    return proxy_list


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
proxies = get_proxies_from_socks_proxy_net()
proxy_list = [create_proxy_record(None, 80, "NONE"), *proxies]
logger.info("Saving %d SOCKS proxies to %s...", len(proxies), filename)
with open(filename, 'w') as f:
    json.dump({"customProxyList": proxy_list}, f, indent=2)
logger.info("Successfully generated %s.", filename)
