"""Let a dormant bloodline awaken: the right moon, place and act, and a yes."""
import alarms
import clock
import services
import sims4.log
from sims.occult.occult_enums import OccultType
from sims.sim_info_types import Age
from sims4.localization import _create_localized_string
from sims4.resources import Types
from terrain import get_water_depth
from ui.ui_dialog import UiDialogOkCancel
from zone import Zone

from gravida import surroundings
from gravida.bloodlines import AWAKE, DORMANT, OURS, may_awaken
from gravida.hooks import run_after
from gravida.ids import text_key
from gravida.marks import dormant_type
from gravida.pregnancy import _moon, _places, _recent_foods, now

logger = sims4.log.Logger('Gravida')
MINUTES = 10  # often enough to notice a short swim
PLASMA_HOURS = 2
# What soaking in the Moondew Spring leaves behind, one of these at random.
SPRING = ('buff_EP19World_FeelingEmotional', 'buff_EP19World_OverwhelmedwithEmotions',
          'buff_EP19World_InspiredbySprings', 'buff_EP19World_EmpoweringEmotions')
MAGIC = ('buff_Cauldron_Potion_', 'buff_MagicHQ_BrowseBooks')
MOTE = 'object_witchoccult_magicmote'
STARGAZED = 'Buff_RecentStargaze'


class _Owner:
    """Alarms need an owner that stays alive."""


_owner = _Owner()
_alarm = None
_asked = {}  # Sim id: the night we last asked


def signs(sim_info):
    """What this Sim is doing now that could wake a bloodline."""
    sim = sim_info.get_sim_instance()
    if sim is None:
        return set()
    buffs = [buff.__name__ for buff in sim_info.Buffs.get_active_buff_types()]
    found = set()
    if 'plasma' in _recent_foods(sim_info, PLASMA_HOURS):
        found.add('plasma')
    # Pools do not count as depth, the sea does.
    if get_water_depth(sim.position.x, sim.position.z, sim.location.level) > 0:
        found.add('sea')
    if any(buff in SPRING for buff in buffs):
        found.add('spring')
    if any(buff.startswith(MAGIC) for buff in buffs) or surroundings.carries(sim_info, MOTE):
        found.add('magic')
    if (STARGAZED in buffs and 'night sky' in _places(sim_info)
            and surroundings.has_nitelite(sim_info)):
        found.add('starlight')
    return found


def sleeping_kind(sim_info):
    """The type that could awaken in this Sim now or later, or None."""
    if (not sim_info.is_human or sim_info.age < Age.YOUNGADULT or sim_info.is_pregnant
            or sim_info.occult_types & ~OccultType.HUMAN):
        return None
    kind = dormant_type(sim_info)
    return kind if kind in OURS else None


def awaken(sim_info):
    """Turn the dormant bloodline into the real thing."""
    kind = sleeping_kind(sim_info)
    if kind is None:
        return False
    sim_info.occult_tracker.add_occult_type(OccultType[kind])
    _tidy(sim_info)
    return True


def _tidy(sim_info):
    """Once a Sim is an occult, by whatever way, nothing of that type is dormant."""
    kind = dormant_type(sim_info)
    traits = services.get_instance_manager(Types.TRAIT)
    if kind in OURS and sim_info.has_trait(traits.get(AWAKE[kind])):
        sim_info.remove_trait(traits.get(DORMANT[kind]))


def _text(name, *tokens):
    return lambda *_, **__: _create_localized_string(text_key(name), *tokens)


def ask(sim_info, kind):
    def answered(dialog):
        try:
            if dialog.accepted:
                awaken(sim_info)
        except Exception:
            logger.exception('Could not awaken a bloodline')
    name = 'awaken_' + kind.lower()
    dialog = UiDialogOkCancel.TunableFactory().default(
        sim_info, title=_text(name), text=_text(name + '_text', sim_info),
        text_ok=_text('awaken_yes'), text_cancel=_text('awaken_no'))
    dialog.add_listener(answered)
    dialog.show_dialog()


def check(sim_info):
    """Ask at most once a night."""
    kind = sleeping_kind(sim_info)
    if kind is None:
        _tidy(sim_info)
        return False
    if services.time_service().is_day_time():
        return False
    region, night = services.current_region(), int((now() - 12) // 24)
    if _asked.get(sim_info.sim_id) == night or not may_awaken(
            kind, _moon(), getattr(region, 'guid64', None), signs(sim_info)):
        return False
    _asked[sim_info.sim_id] = night
    ask(sim_info, kind)
    return True


def _check_all(_=None):
    for sim in list(services.sim_info_manager().instanced_sims_gen()):
        try:
            # Only Sims the player controls; nobody else awakens alone.
            if sim.sim_info.is_selectable:
                check(sim.sim_info)
        except Exception:
            logger.exception('Could not look for a dormant bloodline')


def _start(_zone):
    global _alarm
    _asked.clear()
    if _alarm is not None:
        _alarm.cancel()
    _alarm = alarms.add_alarm(_owner, clock.interval_in_sim_minutes(MINUTES), _check_all,
                              repeating=True)


run_after(Zone, 'on_loading_screen_animation_finished', _start)
