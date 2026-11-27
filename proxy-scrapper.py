import json
from ipaddress import ip_address

import requests
from lxml import html

filename = 'proxylist.jdproxies'
user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' \
             '(KHTML, like Gecko) Chrome/78.0.3904.108 Safari/537.36'


def create_proxy_record(address, port, type, enabled):
    proxy_record = dict()
    proxy_preferences = dict()
    proxy_preferences["username"] = None
    proxy_preferences["password"] = None
    proxy_preferences["port"] = port
    proxy_preferences["address"] = address
    proxy_preferences["type"] = type
    proxy_preferences['preferNativeImplementation'] = False
    proxy_preferences['resolveHostName'] = False
    proxy_preferences['connectMethodPreferred'] = False
    proxy_record['proxy'] = proxy_preferences
    proxy_record['rangeRequestsSupported'] = True
    proxy_record['filter'] = None
    proxy_record['pac'] = False
    proxy_record['reconnectSupported'] = False
    proxy_record['enabled'] = enabled
    json_data = proxy_record
    return json_data


def create_json_structure(proxies):
    proxylist_json_structure = dict()
    proxylist_json_structure["customProxyList"] = proxies
    return proxylist_json_structure


def get_proxies_from_socks_proxy_net():
    print("Downloading the proxy list from socks-proxy.net...", flush=True)
    response = requests.get(
        'https://socks-proxy.net/', headers={'User-Agent': user_agent}, timeout=20
    )
    response.raise_for_status()
    print("Reading the SOCKS proxy table...", flush=True)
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
            proxy_list.append(create_proxy_record(address, port, proxy_type, enabled=True))

    if not proxy_list:
        raise RuntimeError("SOCKS proxy table contains no valid entries")
    return proxy_list


proxy_list = list([create_proxy_record(type="NONE", address=None, port=80, enabled=True)])
proxy_list = proxy_list + get_proxies_from_socks_proxy_net()
json_output = create_json_structure(proxy_list)
print(f"Saving {len(proxy_list) - 1} SOCKS proxies to {filename}...", flush=True)
with open(filename, 'w') as f:
    json.dump(json_output, f, indent=2)
print(f"Successfully generated {filename}.")
