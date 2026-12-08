# Input: logcat -v epoch, only Shell and VrRuntimeService tags.
# Shared recenter sequence covers Meta button and Quick Controls.
# reset.sh also checks current process PIDs and freshness before mutation.
function clear_sequence() { armed=0; start=0; shellpid=0; runtimepid=0; runtime_time=0 }
BEGIN { clear_sequence() }
{
    if ($1 !~ /^[0-9]+\.[0-9]+$/ || $2 !~ /^[0-9]+$/) next
    t=$1+0; pid=$2+0
    if (t < cutoff) next
    if (armed && (t<start || t-start>10)) clear_sequence()
    if (index($0, "Shell") && index($0, "with event name recenterInitiated")) {
        clear_sequence(); armed=1; start=t; shellpid=pid
        next
    }
    if (armed && index($0, "VrRuntimeService: RuntimeServiceSDKServer::RecenterLocalSpace_Internal")) {
        runtimepid=pid; runtime_time=t
        next
    }
    if (index($0, "Shell") && index($0, "with event name recenterComplete")) {
        if (armed && pid==shellpid && runtimepid && t-runtime_time>=0 && t-runtime_time<=0.25 && t-start>=0.1) {
            printf "%.3f %d %d\n",t,shellpid,runtimepid
            fflush()
        }
        clear_sequence()
    }
}
