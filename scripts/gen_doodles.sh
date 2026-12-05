#!/bin/zsh
# 只画插画、不写字。用法（key 只写在命令行里，不进文件）：
#   APIKEYLINK_KEY=sk-... zsh gen_doodles.sh 工作目录 [编号 ...]
# 读 工作目录/doodle-prompts/N.md，每个编号并发出 a、b 两版到 工作目录/doodles/N-a|b/
# 重画某个编号时，旧图先挪到 doodles/_old/，所以 doodles/N-v/ 里永远只有最新一张。
# 一批大约 40 秒到 2 分钟。全部成功退出码 0；有失败会列出编号并退出 1，只重跑那几个编号即可。
setopt no_nomatch
SK="${0:A:h}"; W="${1:A}"; shift
[[ -z $APIKEYLINK_KEY ]] && { echo "缺 APIKEYLINK_KEY：请让用户提供，只放在命令行里"; exit 1; }
REF=$SK/../assets/style-ref-notext.png
N=($@); [[ -z $N ]] && N=(${(f)"$(ls $W/doodle-prompts | sed 's/\.md$//')"})
TS=$(date +%H%M%S); mkdir -p $W/doodles
for n in $N; do for v in a b; do
  if ls $W/doodles/$n-$v/*.png >/dev/null 2>&1; then mkdir -p $W/doodles/_old; mv $W/doodles/$n-$v $W/doodles/_old/$n-$v-$TS; fi
  python3 $SK/edit.py $REF "$(cat $W/doodle-prompts/$n.md)" --size 1024x1024 --out $W/doodles/$n-$v > $W/doodles/.log-$n-$v 2>&1 &
done; done; wait
FAIL=()
for n in $N; do for v in a b; do
  if ! ls $W/doodles/$n-$v/*.png >/dev/null 2>&1; then
    FAIL+=$n-$v; echo "失败 $n-$v: $(grep -m1 -E 'HTTP|Error' $W/doodles/.log-$n-$v)"
    [[ -d $W/doodles/_old/$n-$v-$TS ]] && { rm -rf $W/doodles/$n-$v; mv $W/doodles/_old/$n-$v-$TS $W/doodles/$n-$v; echo "  已把旧图放回 $n-$v"; }
  fi
done; done
rm -f $W/doodles/.log-*
if [[ -n $FAIL ]]; then echo "失败 ${#FAIL} 张：$FAIL（看上面每张的原因：HTTP 401=key 不对；修好后只重跑这些编号）"; exit 1; fi
echo "全部成功：$(( ${#N} * 2 )) 张"
