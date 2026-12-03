from afhamxproxies import AfhamXProxies, SessionPool

# Reads AFHAMXPROXIES_API_KEY from environment
client = AfhamXProxies(pool="resi", country="us", state="california", hold="30m")

print("Proxy URL:", client.proxy_url())
print("cURL:", client.curl_command())

with client.sticky(country="de") as sticky:
    print("Sticky IP:", sticky.check_ip())
    sticky.rotate_session()
    print("Rotated IP:", sticky.check_ip())

pool = SessionPool(client, size=3, country="gb")
idx, slot = pool.next_slot()
print(f"Slot {idx}:", slot.proxy_url())
