# Команды для просмотра владельцем Linux Mint

Для этого компьютера проверены ядро 7.0.0-43-generic, драйвер NVIDIA 595.99.02 и домен RAPL package-0. Команды ниже предназначены для выполнения владельцем после просмотра. Первая группа меняет права только одного счётчика энергии пакета CPU. Для дискретной GPU используется nvidia-smi. Счётчики дочерних доменов не суммируются с пакетом.

## Чтение счётчика на текущую загрузку

Проверить имя и файл. На этой машине список групп нужно обновить повторным входом в сеанс после usermod.

```bash
cat /sys/class/powercap/intel-rapl:0/name
stat -Lc '%U %G %A %n' /sys/class/powercap/intel-rapl:0/energy_uj
getent group ccr-energy || sudo groupadd --system ccr-energy
sudo usermod -aG ccr-energy "$(id -un)"
sudo chgrp ccr-energy /sys/class/powercap/intel-rapl:0/energy_uj
sudo chmod g+r /sys/class/powercap/intel-rapl:0/energy_uj
```

После нового входа проверить обычным пользователем и запустить пятиминутную запись. Нужны 601 парное измерение, максимум одна секунда между соседними точками. Это проверка приборов. Для EXP-007 дополнительно нужны замеры простоя и три сравнимых блока работы.

```bash
cd ~/Projects/ccr-lite
head -1 /sys/class/powercap/intel-rapl:0/energy_uj
nvidia-smi --query-gpu=power.draw --format=csv,noheader
python3 analysis/energy_pilot.py results/energy_pilot_01.csv
```

Чтобы право восстанавливалось после перезагрузки, владелец может создать /etc/udev/rules.d/81-ccr-energy.rules со следующими двумя действиями в одной строке. Проверить имя домена после смены ядра. Для отмены удалить созданное правило, перезагрузить правила и восстановить владельца и режим ниже.

```text
ACTION=="add", SUBSYSTEM=="powercap", KERNEL=="intel-rapl:0", ATTR{name}=="package-0", RUN+="/usr/bin/chgrp ccr-energy /sys%p/energy_uj", RUN+="/usr/bin/chmod g+r /sys%p/energy_uj"
```

```bash
sudo udevadm control --reload-rules
# При отмене, если начальный владелец группы был root и режим 0400:
sudo chmod 0400 /sys/class/powercap/intel-rapl:0/energy_uj
sudo chgrp root /sys/class/powercap/intel-rapl:0/energy_uj
```

Если доступ или показания недоступны, зарегистрировать разрыв измерения. Розеточный измеритель с журналом измеряет весь компьютер и требует отдельной маркировки; он не даёт раздельных джоулей CPU и GPU.

## Версии на время серии

Для серии избегать перезагрузок и обновления драйвера, ядра или службы. Перед административными изменениями просмотреть список установленных метапакетов ядра и пакетов NVIDIA, а также существующие удержания. Сохранить только новые удержания, чтобы позже отменить ровно их. Пример для установленной ветки 595 и Mint/Ubuntu HWE:

```bash
apt-mark showhold
dpkg-query -W -f='${binary:Package} ${db:Status-Status}\n' | awk '$2=="installed" && ($1 ~ /^linux-(generic|image-generic|headers-generic)-hwe-24\.04$/ || ($1 ~ /nvidia/ && $1 ~ /595/)) {print $1}' | LC_ALL=C sort -u > /tmp/ccr-proposed-holds.txt
apt-mark showhold | LC_ALL=C sort -u > /tmp/ccr-preexisting-holds.txt
LC_ALL=C comm -23 /tmp/ccr-proposed-holds.txt /tmp/ccr-preexisting-holds.txt > /tmp/ccr-new-holds.txt
cat /tmp/ccr-new-holds.txt
# После просмотра владельцем:
xargs -r sudo apt-mark hold < /tmp/ccr-new-holds.txt
# После завершения серии, с тем же сохранённым списком:
xargs -r sudo apt-mark unhold < /tmp/ccr-new-holds.txt
```

Для многодневной работы сохранить список новых удержаний в домашней папке до перезагрузки. На машине /usr/local/bin/ollama не принадлежит пакету dpkg. Удержание APT на него не действует. Оставить текущую установку 0.34.4 на время серии; проверить версию API, digest весов и фактическое размещение перед работой. Код останавливает эксперимент при несовпадении. Обновления безопасности снова включить после серии.
