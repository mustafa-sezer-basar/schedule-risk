"""The worked example: a twenty-activity ERP replacement.

The shape matters more than the labels. Four streams of work run in parallel -
data migration, configuration and build, infrastructure, and training - and
they converge on the same three merge points before go-live. That convergence
is the whole point: every merge is a place where the project waits for the
slowest of several independent things, and waiting for the slowest of several
is not the same as waiting for the average of several.

The estimates are invented, and they are meant to be recognisable rather than
authoritative: data cleansing has a long tail because it always does, go-live
has a short one because it is a rehearsed procedure. Nothing in the findings
depends on these particular numbers - the merge-bias study reproduces the same
effect on networks with no labels at all.

TR:

İşlenmiş örnek: yirmi faaliyetlik bir ERP değişimi.

Etiketlerden çok şekli önemli. Dört iş akışı paralel gidiyor; veri göçü,
yapılandırma ve geliştirme, altyapı, ve eğitim, ve devreye alma öncesinde
aynı üç birleşme noktasında buluşuyorlar. Asıl mesele bu buluşma: her birleşme,
projenin birkaç bağımsız işin **en yavaşını** beklediği bir yer; ve birkaç
şeyin en yavaşını beklemek, ortalamasını beklemekle aynı şey değil.

Tahminler uydurma ve otoriter değil tanıdık olmayı hedefliyor: veri temizlemenin
uzun bir kuyruğu var çünkü hep vardır, devreye almanın kısa çünkü provası
yapılmış bir prosedür. Bulguların hiçbiri bu belirli sayılara bağlı değil; birleşme yanlılığı çalışması aynı etkiyi hiç etiketi olmayan ağlarda da
üretiyor.
"""

from __future__ import annotations

from .network import Activity, Network

ACTIVITIES = [
    Activity("charter", "Project charter and scope", 3, 5, 10),
    Activity("team", "Team onboarding", 2, 4, 9, ("charter",)),
    Activity("infra_spec", "Environment sizing", 3, 5, 9, ("charter",)),
    # ---- data migration ----
    Activity("data_audit", "Legacy data audit", 5, 10, 25, ("team",)),
    Activity("data_map", "Field mapping", 5, 8, 15, ("data_audit",)),
    Activity("data_clean", "Data cleansing", 10, 20, 60, ("data_map",)),
    Activity("data_load", "Trial load and reconcile", 4, 7, 18, ("data_clean",)),
    # ---- configuration and build ----
    Activity("process_design", "To-be process design", 8, 14, 24, ("team",)),
    Activity("config", "System configuration", 10, 18, 32, ("process_design",)),
    Activity("custom_dev", "Custom development", 12, 22, 50, ("process_design",)),
    Activity("integration", "Interface build", 8, 15, 35, ("config", "custom_dev")),
    # ---- infrastructure ----
    Activity("infra_build", "Environment build", 5, 9, 20, ("infra_spec",)),
    Activity("security_review", "Security review", 3, 6, 14, ("infra_build",)),
    # ---- change and training ----
    Activity("training_plan", "Training plan", 3, 6, 12, ("process_design",)),
    Activity("materials", "Training materials", 5, 9, 18, ("training_plan",)),
    Activity("train_users", "User training", 5, 8, 15, ("materials", "config")),
    # ---- convergence ----
    Activity(
        "sit", "System integration test", 6, 10, 22, ("integration", "data_load", "infra_build")
    ),
    Activity("uat", "User acceptance test", 8, 14, 30, ("sit", "train_users")),
    Activity("cutover_plan", "Cutover plan and rehearsal", 4, 7, 15, ("uat", "security_review")),
    Activity("golive", "Go-live", 2, 3, 7, ("cutover_plan",)),
]

STREAMS = {
    "data_audit": "data",
    "data_map": "data",
    "data_clean": "data",
    "data_load": "data",
    "process_design": "build",
    "config": "build",
    "custom_dev": "build",
    "integration": "build",
    "infra_spec": "infra",
    "infra_build": "infra",
    "security_review": "infra",
    "training_plan": "change",
    "materials": "change",
    "train_users": "change",
}
"""Which stream each activity belongs to, for the figures only.

TR: Her faaliyetin hangi akışa ait olduğu; yalnızca şekiller için.
"""


def network() -> Network:
    """The case network, built fresh each call so studies cannot mutate it.

    TR: Örnek ağ; çalışmalar onu değiştiremesin diye her çağrıda yeniden
    kuruluyor.
    """
    return Network(list(ACTIVITIES))


def parallel_paths(count: int, optimistic: float = 10, likely: float = 20, pessimistic: float = 50):
    """A network of ``count`` identical independent tasks, all merging at once.

    Deliberately the smallest network that shows merge bias, and deliberately
    label-free. Every path has the same expected duration, so a deterministic
    schedule prints the same finish date no matter how many paths there are.

    TR:

    ``count`` adet birebir aynı, bağımsız görevin tek bir noktada birleştiği
    bir ağ.

    Birleşme yanlılığını gösteren en küçük ağ, ve bilinçli olarak etiketsiz.
    Her yolun beklenen süresi aynı; yani deterministik bir takvim, kaç yol
    olursa olsun aynı bitiş tarihini basıyor.
    """
    tasks = [
        Activity(f"path_{i}", f"Path {i}", optimistic, likely, pessimistic)
        for i in range(count)
    ]
    merge = Activity("merge", "Merge", 0, 0, 0, tuple(t.key for t in tasks))
    return Network([*tasks, merge])
