path = "/root/kernel_m326b/drivers/misc/mediatek/geniezone/gz-trusty/trusty-virtio.c"

with open(path, "r") as f:
    content = f.read()

# 1. Restore the probe order: trusty_thread_create -> trusty_thread_rdy -> trusty_virtio_add_devices
old_order = """	ret = trusty_virtio_add_devices(tctx);
	if (ret) {
		dev_info(&pdev->dev, "Failed to add virtio devices\\n");
		goto err_add_devices;
	}

	ret = trusty_thread_create(tctx);
	if (ret)
		goto err_thread_create;

	ret = trusty_thread_rdy(tctx);
	if (ret)
		goto err_thread_rdy;"""

new_order = """	ret = trusty_thread_create(tctx);
	if (ret)
		goto err_thread_create;

	ret = trusty_thread_rdy(tctx);
	if (ret)
		goto err_thread_rdy;

	ret = trusty_virtio_add_devices(tctx);
	if (ret) {
		dev_info(&pdev->dev, "Failed to add virtio devices\\n");
		goto err_add_devices;
	}"""

if old_order in content:
    content = content.replace(old_order, new_order, 1)
    print("Reverted probe order to standard!")

# 2. Ensure check_all_vqs has NULL check and mlock
old_check = """static void check_all_vqs(struct trusty_ctx *tctx)
{
	uint i;
	struct trusty_vdev *tvdev;

	list_for_each_entry(tvdev, &tctx->vdev_list, node) {
		for (i = 0; i < tvdev->vring_num; i++) {
			/* vq->vq.callback(&vq->vq);  trusty_virtio_notify */
			vring_interrupt(0, tvdev->vrings[i].vq);
		}
	}
}"""

target_check = """static void check_all_vqs(struct trusty_ctx *tctx)
{
	uint i;
	struct trusty_vdev *tvdev;

	if (!tctx)
		return;

	mutex_lock(&tctx->mlock);
	list_for_each_entry(tvdev, &tctx->vdev_list, node) {
		for (i = 0; i < tvdev->vring_num; i++) {
			/* vq->vq.callback(&vq->vq);  trusty_virtio_notify */
			if (tvdev->vrings[i].vq)
				vring_interrupt(0, tvdev->vrings[i].vq);
		}
	}
	mutex_unlock(&tctx->mlock);
}"""

if old_check in content:
    content = content.replace(old_check, target_check, 1)
    print("Applied target check_all_vqs with NULL check!")
else:
    # Check if already has mutex_lock
    print("check_all_vqs already patched or modified, checking...")

with open(path, "w") as f:
    f.write(content)

print("Patching complete!")
