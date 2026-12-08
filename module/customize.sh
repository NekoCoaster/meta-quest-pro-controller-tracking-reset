#!/system/bin/sh
[ "$BOOTMODE" = true ] || abort 'Install from the Singularity/Magisk app, not recovery.'
[ "$ARCH" = arm64 ] || abort 'Only arm64 Quest Pro is supported.'
[ "$(/system/bin/getprop ro.product.device)" = seacliff ] || abort 'Only Quest Pro/seacliff is supported.'
[ "$(/system/bin/getprop ro.build.version.incremental)" = 51503870024400340 ] || abort 'This firmware has not been validated; installation refused.'
set_perm_recursive "$MODPATH" 0 0 0755 0644
for script in common.sh reset.sh watcher.sh service.sh action.sh; do
    set_perm "$MODPATH/$script" 0 0 0755
done
ui_print 'Quest Pro controller tracking recovery'
ui_print 'Meta-button recenter or Quick Controls Reset View triggers recovery.'
ui_print 'At most one reset per 90 seconds. Action provides manual recovery.'
ui_print 'Recovery runs locally; firmware and pairing are left unchanged.'
ui_print 'All runtime state is in verified /dev tmpfs; no persistent runtime logs.'
ui_print 'Automatic listener starts after the next boot.'
