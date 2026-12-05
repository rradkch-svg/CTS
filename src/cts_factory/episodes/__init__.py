"""Episode scene registry and built-in episode modules."""

from cts_factory.episodes.base import (
    EpisodeScene,
    get_scene,
    list_scenes,
    register_scene,
    unregister_scene,
)
from cts_factory.episodes.ep01_elevator_safety_brake import ElevatorSafetyBrakeScene
from cts_factory.episodes.ep02_submersible_implosion_physics import SubmersibleImplosionScene
from cts_factory.episodes.ep03_bank_vault_lock import BankVaultLockScene
from cts_factory.episodes.ep04_tacoma_bridge_flutter import TacomaBridgeFlutterScene
from cts_factory.episodes.ep05_car_differential_gear import CarDifferentialGearScene
from cts_factory.episodes.ep06_skywalk_bolt_load import SkywalkBoltLoadScene
from cts_factory.episodes.ep07_jet_engine_bird_strike import JetEngineBirdStrikeScene
from cts_factory.episodes.ep08_dam_spillway_cavitation import DamSpillwayCavitationScene
from cts_factory.episodes.ep09_spacecraft_heat_shield import SpacecraftHeatShieldScene
from cts_factory.episodes.ep10_roller_coaster_rollback import RollerCoasterRollbackScene
from cts_factory.episodes.ep11_cordless_drill_planetary_gear import CordlessDrillPlanetaryGearScene
from cts_factory.episodes.ep12_car_airbag_explosion import CarAirbagExplosionScene
from cts_factory.episodes.ep13_nuclear_submarine_ballast import NuclearSubmarineBallastScene
from cts_factory.episodes.ep14_bullet_train_nose_boom import BulletTrainNoseBoomScene
from cts_factory.episodes.ep15_skyscraper_mass_damper import SkyscraperMassDamperScene
from cts_factory.episodes.ep16_semi_truck_air_brakes import SemiTruckAirBrakesScene
from cts_factory.episodes.ep17_impact_wrench_hammer import ImpactWrenchHammerScene
from cts_factory.episodes.ep18_jet_thrust_reverser import JetThrustReverserScene
from cts_factory.episodes.ep19_comet_square_windows import CometSquareWindowsScene
from cts_factory.episodes.ep20_panama_canal_locks import PanamaCanalLocksScene
from cts_factory.episodes.ep21_manual_gearbox_synchro import ManualGearboxSynchroScene
from cts_factory.episodes.ep22_table_saw_5ms_brake import TableSaw5msBrakeScene
from cts_factory.episodes.ep23_seatbelt_inertia_lock import SeatbeltInertiaLockScene
from cts_factory.episodes.ep24_tank_car_vacuum_implosion import TankCarVacuumImplosionScene
from cts_factory.episodes.ep25_carrier_arresting_cable import CarrierArrestingCableScene
from cts_factory.episodes.ep26_chainsaw_kickback_brake import ChainsawKickbackBrakeScene
from cts_factory.episodes.ep27_torque_converter_idle import TorqueConverterIdleScene
from cts_factory.episodes.ep28_helicopter_autorotation import HelicopterAutorotationScene

__all__ = [
    "BankVaultLockScene",
    "BulletTrainNoseBoomScene",
    "CarAirbagExplosionScene",
    "CarDifferentialGearScene",
    "CarrierArrestingCableScene",
    "ChainsawKickbackBrakeScene",
    "CometSquareWindowsScene",
    "CordlessDrillPlanetaryGearScene",
    "DamSpillwayCavitationScene",
    "ElevatorSafetyBrakeScene",
    "EpisodeScene",
    "HelicopterAutorotationScene",
    "ImpactWrenchHammerScene",
    "JetEngineBirdStrikeScene",
    "JetThrustReverserScene",
    "ManualGearboxSynchroScene",
    "NuclearSubmarineBallastScene",
    "PanamaCanalLocksScene",
    "RollerCoasterRollbackScene",
    "SeatbeltInertiaLockScene",
    "SemiTruckAirBrakesScene",
    "SkyscraperMassDamperScene",
    "SkywalkBoltLoadScene",
    "SpacecraftHeatShieldScene",
    "SubmersibleImplosionScene",
    "TableSaw5msBrakeScene",
    "TacomaBridgeFlutterScene",
    "TankCarVacuumImplosionScene",
    "TorqueConverterIdleScene",
    "get_scene",
    "list_scenes",
    "register_scene",
    "unregister_scene",
]
