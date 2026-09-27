path = "/root/kernel_m326b/drivers/misc/mediatek/geniezone/gz-trusty/trusty-virtio.c"

with open(path, "r") as f:
    content = f.read()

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

new_check = """static void check_all_vqs(struct trusty_ctx *tctx)
{
	uint i;
	struct trusty_vdev *tvdev;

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

assert old_check in content, "old_check not found!"
content = content.replace(old_check, new_check, 1)

old_probe = """	ret = trusty_thread_create(tctx);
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

new_probe = """	ret = trusty_virtio_add_devices(tctx);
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

assert old_probe in content, "old_probe not found!"
content = content.replace(old_probe, new_probe, 1)

with open(path, "w") as f:
    f.write(content)

print("trusty-virtio.c patched successfully!")
