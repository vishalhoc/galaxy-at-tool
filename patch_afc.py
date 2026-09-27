path = "/root/kernel_m326b/drivers/power/supply/mediatek/charger/afc_charger.c"

with open(path, "r") as f:
    content = f.read()

old_block = """	if (!pdata)
		pdata = gpio_afc_get_dt(dev);

	ddata = devm_kzalloc(dev, sizeof(*ddata), GFP_KERNEL);"""

new_block = """	if (!pdata) {
		pdata = gpio_afc_get_dt(dev);
		if (IS_ERR_OR_NULL(pdata)) {
			pr_err("%s, failed to get pdata (%ld)\\n", __func__, PTR_ERR(pdata));
			return PTR_ERR(pdata) ? PTR_ERR(pdata) : -ENODEV;
		}
	}

	ddata = devm_kzalloc(dev, sizeof(*ddata), GFP_KERNEL);"""

assert old_block in content, "old_block not found in afc_charger.c!"
content = content.replace(old_block, new_block, 1)

with open(path, "w") as f:
    f.write(content)

print("afc_charger.c patched successfully!")
