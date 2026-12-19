import math
from typing import Dict, List, Any, Union
from worlds.AutoWorld import WebWorld, World
from BaseClasses import Region, ItemClassification, CollectionState, Tutorial

from .items import item_table, item_name_groups, filler_items, costume_items, trap_items, item_limited_group, ACTItem, ACTItemData
from .items import shell_items as unshuffled_shell_items
from .locations import location_table, location_name_groups, location_total, shell_locations, ACTLocation
from .regions import ACT_regions
from .rules import set_location_rules, set_region_rules
from .options import ACTGameOptions


class ACTWeb(WebWorld):
    theme: str = "ocean"
    game: str = "Another Crab's Treasure"

    setup_en = Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up the Archipelago randomizer for Another Crab's Treasure.",
        "English",
        "setup_en.md",
        "setup/en",
        ["Automagic00", "Lewis N", "Jeffdev"]
    )

    tutorials = [setup_en]

class ACTWorld(World):
    """
    Another Crab's Treasure is an underwater souls-like with a charming art style and a quirky sense of humor.
    """
    game: str = "Another Crab's Treasure"
    web = ACTWeb()
    ut_can_gen_without_yaml = True

    def __init__(self, multiworld, player: int):
        super().__init__(multiworld, player)
        self.shell_items = list(unshuffled_shell_items)

    options_dataclass = ACTGameOptions
    options: ACTGameOptions
    item_name_groups = item_name_groups
    location_name_groups = location_name_groups
    location_total = location_total
    location_name_to_id = {data.name: data.location_id for data in location_table.values() if data.location_id is not None}
    item_name_to_id = {data.name: data.item_id for data in item_table.values() if data.item_id is not None}

    slot_data_items = List[ACTItem]
    placed_shells = List[ACTLocation]

    def generate_early(self):
        if hasattr(self.multiworld, "re_gen_passthrough"):
            slot_data = self.multiworld.re_gen_passthrough.get(self.game)
            if slot_data:
                slot_option_names = (
                    "microplastic_multiplier",
                    "death_link",
                    "shell_rando_enabled",
                    "goal",
                    "fork_location",
                    "allow_forkless",
                    "logic_rules",
                    "shelleport_location",
                    "fishing_line_location",
                    "pristine_pearl_location",
                    "randomfuse",
                    "conch_shell",
                    "crown_of_a_bleached_king",
                    "remove_costumes",
                    "trapamount",
                    "ngplus_bosses",
                    "ngplus_stowaways",
                    "ngplus_slots",
                )
                for option_name in slot_option_names:
                    getattr(self.options, option_name).value = slot_data[option_name]

                if slot_data["shell_rando_enabled"]:
                    shell_rando = slot_data["shell_rando"]
                    missing_locations = [
                        location_name
                        for location_name in shell_locations
                        if location_name not in shell_rando
                    ]
                    if missing_locations:
                        raise ValueError(
                            "Universal Tracker shell_rando data is missing locations: "
                            + ", ".join(missing_locations)
                        )

                    self.shell_items = [
                        shell_rando[location_name]
                        for location_name in shell_locations
                    ]

        # early fork shuffling
        if self.options.fork_location == "shuffled_early_local" and not self.options.allow_forkless:
            self.multiworld.local_early_items[self.player]["Fork"] = 1
        if self.options.fork_location == "shuffled_early_global" and not self.options.allow_forkless:
            self.multiworld.early_items[self.player]["Fork"] = 1

        # early shelleport shuffling
        if self.options.shelleport_location == "shuffled_early_local":
            self.multiworld.local_early_items[self.player]["Shelleport"] = 1
        if self.options.shelleport_location == "shuffled_early_global":
            self.multiworld.early_items[self.player]["Shelleport"] = 1

        # early fishing line shuffling
        if self.options.fishing_line_location == "shuffled_early_local":
            self.multiworld.local_early_items[self.player]["Fishing Line"] = 1
        if self.options.fishing_line_location == "shuffled_early_global":
            self.multiworld.early_items[self.player]["Fishing Line"] = 1

        # early pristine pearl shuffling
        if self.options.pristine_pearl_location == "shuffled_early_local":
            self.multiworld.local_early_items[self.player]["Pristine Pearl"] = 1
        if self.options.pristine_pearl_location == "shuffled_early_global":
            self.multiworld.early_items[self.player]["Pristine Pearl"] = 1  

    def get_regions_to_exclude(self) -> List[str]:
        if self.options.goal == "home":
            return []
        if self.options.goal == "roland":
            return ["The Unfathom", "Abyssal Plains", "The Old Ocean", "Bottom of The Drain",
                    "Trash Island", "New Carcinia Ruins"]
        if self.options.goal == "voltai":
            return ["Pinbarge", "The Unfathom", "Abyssal Plains", "The Old Ocean",
                    "Bottom of The Drain", "Trash Island", "New Carcinia Ruins"]
        if self.options.goal == "magista":
            return ["Moon Snail Skills", "Reef's Edge", "Reef's Edge - Items Behind Grapple", "New Carcinia",
                    "The Sands Between", "The Sands Between - Post Pagurus", 
                    "The Sands Between - Grapple to East of Grove",
                    "Southern Town Ridge", "Secluded Ridge - Past Eelectrocute", "Secluded Ridge",
                    "Trashbin Plateau", "Expired Grove", "Expired Grove - Village",
                    "Expired Grove - Raised Platforms", "Flotsam Vale",
                    "Flotsam Vale - Post Ceviche Sisters", "Flotsam Vale - Consortium Arena",
                    "Scuttleport - Entrance","Scuttleport - Towers 1 and 2","Scuttleport - Towers 3 and 4",
                    "Scuttleport - Voltai Arena", "Pinbarge", "The Unfathom", "Abyssal Plains",
                    "The Old Ocean", "Bottom of The Drain", "Trash Island", "New Carcinia Ruins"]
        raise ValueError(f"Unsupported Another Crab's Treasure goal: {self.options.goal}")

    def shell_location_is_in_regions(self, location_name: str, regions: List[str]) -> bool:
        region_name = location_table[location_name].region
        if region_name in regions:
            return True

        region = self.multiworld.get_region(region_name, self.player)
        parent_regions = [
            entrance.parent_region
            for entrance in region.entrances
            if entrance.parent_region is not None
        ]
        return bool(parent_regions) and all(
            parent_region.name in regions
            for parent_region in parent_regions
        )

    def shell_location_is_available(self, location_name: str) -> bool:
        return not self.shell_location_is_in_regions(location_name, self.get_regions_to_exclude())

    def get_locations(self):
        return self.multiworld.get_locations(self.player)

    def pre_fill(self):
        state = CollectionState(self.multiworld)
        
        #Shuffle Shell Event Locations
        is_ut_regeneration = hasattr(self.multiworld, "re_gen_passthrough")
        if self.options.shell_rando_enabled == True and not is_ut_regeneration:
                              
            self.random.shuffle(self.shell_items)
            randoVerified: bool = False
            shell_at_soda: ACTItemData = item_table[self.shell_items[shell_locations.index("Soda Can")]]
            plug_fuse_location: str = shell_locations[self.shell_items.index("Plug Fuse")]
            prevented_shells_at_soda = ["Piggy Bank", "Crab Husk", "Rubber Duck", "Baby Shoe", "Dentures"]
            prevented_plug_regions = ["Scuttleport - Entrance","Scuttleport - Towers 1 and 2","Scuttleport - Towers 3 and 4","Scuttleport - Voltai Arena","Pinbarge","The Unfathom","Abyssal Plains","The Old Ocean","Bottom of The Drain","Trash Island","New Carcinia Ruins"]
            
            #Make sure shell rando will work
            while randoVerified == False:
                #Make sure soda can has something usable for combat if forkless enabled
                if self.options.allow_forkless != "disabled" and (shell_at_soda.classification != ItemClassification.progression or any(shell_at_soda.name == element for element in prevented_shells_at_soda)):
                    self.random.shuffle(self.shell_items)
                    shell_at_soda = item_table[self.shell_items[shell_locations.index("Soda Can")]]
                    plug_fuse_location = shell_locations[self.shell_items.index("Plug Fuse")]
                    print("Reshuffling: shell at soda can must do damage. New shell at soda can: " + shell_at_soda.name + ". New plug fuse location: " + plug_fuse_location)
                #Plug is currently in a prevented region, shuffle until it is not
                elif self.options.randomfuse == True and self.shell_location_is_in_regions(
                    shell_locations[self.shell_items.index("Plug Fuse")],
                    prevented_plug_regions
                ):
                    self.random.shuffle(self.shell_items)
                    shell_at_soda = item_table[self.shell_items[shell_locations.index("Soda Can")]]
                    plug_fuse_location = shell_locations[self.shell_items.index("Plug Fuse")]
                    print("Reshuffling: plug fuse must not be in a prevented region. New shell at soda can: " + shell_at_soda.name + ". New plug fuse location: " + plug_fuse_location)
                #Make sure plug fuse is in vanilla location if randomfuse is disabled    
                elif self.options.randomfuse == False:
                    plug_fuse_item_index = self.shell_items.index("Plug Fuse")
                    plug_fuse_location_index = shell_locations.index("Plug Fuse")
                    if plug_fuse_item_index != plug_fuse_location_index:
                        self.shell_items[plug_fuse_item_index], self.shell_items[plug_fuse_location_index] = self.shell_items[plug_fuse_location_index], self.shell_items[plug_fuse_item_index]
                        shell_at_soda = item_table[self.shell_items[shell_locations.index("Soda Can")]]
                        print("Returning fuse to vanilla location. New shell at soda can: " + shell_at_soda.name + ". New plug fuse location: " + plug_fuse_location)
                    else:
                        randoVerified = True
                else:
                    randoVerified = True

            #print (regions_to_exclude)
            for i in range(len(self.shell_items)):
                if self.shell_location_is_available(shell_locations[i]):
                    region = self.multiworld.get_region(location_table[shell_locations[i]].region,self.player)
                    shell_placed_loc = self.multiworld.get_location(shell_locations[i], self.player)
                    shell_placed_loc.place_locked_item(ACTItem(self.player, item_table[self.shell_items[i]], item_table[self.shell_items[i]].classification))
        
        #If shells not randoed
        else:
            for i in range(len(self.shell_items)):
                if self.shell_location_is_available(shell_locations[i]):
                    region = self.multiworld.get_region(location_table[shell_locations[i]].region,self.player)
                    shell_placed_loc = self.multiworld.get_location(shell_locations[i], self.player)
                    shell_placed_loc.place_locked_item(ACTItem(self.player, item_table[self.shell_items[i]], item_table[self.shell_items[i]].classification))

        return super().pre_fill()

    def create_item(self, item: Union[str, ACTItemData]) -> ACTItem:
        return ACTItem(self.player, item if isinstance(item, ACTItemData) else item_table[item])

    # Return list of every shell item in shuffled order for get_all_state() to use before locations are populated in pre-fill.
    def get_pre_fill_items(self):
        return [self.create_item(item_name) for item_name in self.shell_items]

    def create_items(self) -> None:
        ACT_items: List[ACTItem] = []
        self.slot_data_items = []

        items_to_create: Dict[str, int] = {item: data.quantity_in_item_pool for item, data in item_table.items()}

        # removing shells from the total item pool because we only want them shuffled within their own pool
        
        for shells in self.shell_items: 
            items_to_create[shells] = 0

        # yaml options
        if self.options.fork_location == "vanilla_location" and self.options.allow_forkless == "disabled":
            print("vanilla fork")
            fork = self.create_item("Fork")
            if self.options.fork_location == "vanilla_location":
                self.get_location("Fork Pickup").place_locked_item(fork)
                self.location_total -=  1
                items_to_create["Fork"] = 0

        if self.options.shelleport_location:
            shelleport = self.create_item("Shelleport")
            if self.options.shelleport_location == "starting_items":
                print("shelleport starting item")
                self.multiworld.push_precollected(shelleport)
                items_to_create["Shelleport"] = 0
            elif self.options.shelleport_location == "vanilla_location":
                print("vanilla shelleport")
                self.get_location("Shelleport Skill (Moon Snail)").place_locked_item(shelleport)
                self.location_total -=  1
                items_to_create["Shelleport"] = 0

        if self.options.fishing_line_location:
            fishing_line = self.create_item("Fishing Line")
            if self.options.fishing_line_location == "starting_items":
                print("fishing line starting item")
                self.multiworld.push_precollected(fishing_line)
                items_to_create["Fishing Line"] = 0
            elif self.options.fishing_line_location == "vanilla_location":
                print("vanilla fishing line")
                self.get_location("Fishing Line").place_locked_item(fishing_line)
                self.location_total -= 1
                items_to_create["Fishing Line"] = 0

        if self.options.pristine_pearl_location:
            pristine_pearl = self.create_item("Pristine Pearl")
            if self.options.pristine_pearl_location == "vanilla_location":
                print("vanilla pristine pearl")
                self.get_location("Polluted Platoon Pathfinder").place_locked_item(pristine_pearl)
                self.location_total -= 1
                items_to_create["Pristine Pearl"] = 0

        if self.options.remove_costumes:
            for costumes in costume_items: items_to_create[costumes] = 0

        #Remove NG+ Stowaways based on option
        if self.options.ngplus_stowaways.value == False:
            for item_name in item_table:
                if "StowawaysNGPlus" in item_table[item_name].item_group:
                    items_to_create[item_name] = 0

        # Add macguffins required by the selected Home goal options.
        items_to_create["Conch's Shell"] = (
            1 if self.options.conch_shell.value and self.options.goal == "home" else 0
        )

        items_to_create["Crown of a Bleached King"] = (
            1 if self.options.crown_of_a_bleached_king.value and self.options.goal == "home" else 0
        )

        #Exclude regions and items based on goal
        regions_to_exclude = self.get_regions_to_exclude()

        if self.options.goal == "magista":
            for item_name in item_table:
                if "Currency" in item_table[item_name].item_group:
                    items_to_create[item_name] = 0
                if  "Stowaways" in item_table[item_name].item_group:
                    items_to_create[item_name] = 0
                if  "Upgrades" in item_table[item_name].item_group:
                    items_to_create[item_name] = 3
                if  "Costume" in item_table[item_name].item_group:
                    items_to_create[item_name] = 0
                if  item_name == "Captain":
                    items_to_create[item_name] = 1
                if  item_name == "Stainless Relic":
                    items_to_create[item_name] = 0
                if  item_name == "Map Piece - Flotsam Vale":
                    items_to_create[item_name] = 0
                if  item_name == "Map Piece - Heikea":
                    items_to_create[item_name] = 0
                if  item_name == "Map Piece - Pagurus":
                    items_to_create[item_name] = 0
                if  item_name == "Barbed Hook":
                    items_to_create[item_name] = 0
                if  "+" in item_name:
                    items_to_create[item_name] = 0
                if item_name in item_limited_group:
                    items_to_create[item_name] = 0
                if "Adaptations" in item_table[item_name].item_group:
                    items_to_create[item_name] = 0

        individual_locations_to_exclude = []
        if not self.options.ngplus_bosses:
            individual_locations_to_exclude.append("Extremely Rude Snail")

        for location_name in self.location_name_to_id:
            if location_table[location_name].region in regions_to_exclude:
                self.location_total -= 1
            elif location_name in individual_locations_to_exclude:
                self.location_total -= 1
        
        # fill empty locations with filler and traps
        ## I've had some issues with strange generation cases due to this way of handling filler items
        items_total: int = 0

        for item in items_to_create:
            items_total += items_to_create[item]

        total_filler = self.location_total - items_total

        available_filler: List[str] = [filler for filler in items_to_create if (items_to_create[filler] > 0) and item_table[filler].classification == ItemClassification.filler and "Costume" not in item_table[filler].item_group]
        stowaways: List[str] = [stow for stow in item_table if "Stowaways" in item_table[stow].item_group]

        #add NG+ stowaways if settings allow
        if self.options.ngplus_stowaways.value == True:
            stowaways += [stow for stow in item_table if "StowawaysNGPlus" in item_table[stow].item_group]

        print("Available Filler:")
        print(available_filler)
        print(trap_items)
        print("Location Count: " + str(self.location_total))
        print("Item Count: " + str(items_total))
        print("Total Filler: " + str(total_filler))
        if total_filler < 0:
            total_filler = 0

        traps_needed = total_filler * self.options.trapamount.value / 100
        print("Traps needed: " + str(math.floor(traps_needed)))

        #Trap Order for Weights: ['Gunk Trap', 'Scour Trap', 'Bleached Trap', 'Fear Trap', 'Clutz Trap', 'Text Trap', 'Shell Shatter Trap', 'Poison Cocktail Trap', 'Taser Trap']
        for counter in range(0, math.floor(traps_needed)):
            trap_item = self.random.choices(trap_items, weights=[3,2,3,2,1,4,1,1,2],k=1)
            items_to_create[trap_item[0]] += 1

        filler_needed = total_filler - traps_needed
        print("Filler needed: " + str(math.ceil(filler_needed)))

        #Filler Order for Weights: ['Breadclaw', 'Chipclaw', 'Hairclaw', 'Clothesclaw', 'Paperclaw', 'Stapleclaw', 'Carclaw', 'Barbed Hook', 'Shark Egg']
        for counter in range(0, math.ceil(filler_needed)):
            if self.options.goal == "magista":
                filler_item = [(self.random.choice(stowaways))]
            else:
                filler_item = self.random.choices(available_filler,weights=[55,35,50,45,30,10,8,115,10],k=1)
            items_to_create[filler_item[0]] += 1

        # add items to item pool
        for item, quantity in items_to_create.items():
            print("Creating " + str(quantity) + " " + item)
            for i in range(quantity):
                ACT_item: ACTItem = self.create_item(item)
                if item in self.shell_items:
                    self.slot_data_items.append(ACT_item)
                else:
                    ACT_items.append(ACT_item)

        self.multiworld.itempool += ACT_items

    def create_regions(self):

        for region_name in ACT_regions:
            region = Region(region_name, self.player, self.multiworld)
            self.multiworld.regions.append(region)

        for region_name, exits in ACT_regions.items():
            region = self.multiworld.get_region(region_name, self.player)
            region.add_exits(exits)

        regions_to_exclude = self.get_regions_to_exclude()
            # player can complete the game if they can reach the final region/location
        if self.options.goal == "home":
            self.multiworld.completion_condition[self.player] = \
                lambda state: state.can_reach_region(spot = "New Carcinia Ruins", player = self.player)
            
        if self.options.goal == "roland":
            self.multiworld.completion_condition[self.player] = \
                lambda state: state.can_reach_location(spot = "Roland, Venture Crabitalist", player = self.player)
            
        if self.options.goal == "voltai":
            self.multiworld.completion_condition[self.player] = \
                lambda state: state.can_reach_location(spot = "Voltai, The Accumulator", player =self.player)

        if self.options.goal == "magista":
            self.multiworld.completion_condition[self.player] = \
                lambda state: state.can_reach_location(spot = "Magista, Tyrant of Slacktide", player = self.player)

        for location_name in self.location_name_to_id.keys():
            individual_locations_to_exclude = []
            if not self.options.ngplus_bosses:
                individual_locations_to_exclude.append("Extremely Rude Snail")

            isLocationExcluded = (location_name in individual_locations_to_exclude)
            isLocationInExcludedRegion = (location_table[location_name].region in regions_to_exclude)
            if (not isLocationExcluded) and (not isLocationInExcludedRegion):
                region = self.multiworld.get_region(location_table[location_name].region, self.player) 
                location = ACTLocation(self.player, location_table[location_name], region)
                region.locations.append(location)      

        for location_name in shell_locations:
            if self.shell_location_is_available(location_name):
                location_data = location_table[location_name]
                region = self.multiworld.get_region(location_data.region, self.player)
                location = ACTLocation(self.player, location_data, region)
                region.locations.append(location)

    def set_rules(self) -> None:
        set_region_rules(self)
        set_location_rules(self)
    
    def fill_slot_data(self) -> Dict[str, Any]:

        shell_rando: Dict[str,str] = {}
        for i in range(len(self.shell_items)):
            shell_rando.update({shell_locations[i]:self.shell_items[i]})

        slot_data: Dict[str, Any] = {
            "microplastic_multiplier": float(self.options.microplastic_multiplier.value),
            "death_link": bool(self.options.death_link.value),
            "goal": int(self.options.goal.value),
            "fork_location": int(self.options.fork_location.value),
            "allow_forkless": int(self.options.allow_forkless.value),
            "logic_rules": int(self.options.logic_rules.value),
            "shelleport_location": int(self.options.shelleport_location.value),
            "fishing_line_location": int(self.options.fishing_line_location.value),
            "pristine_pearl_location": int(self.options.pristine_pearl_location.value),
            "shell_rando_enabled": bool(self.options.shell_rando_enabled.value > 0),
            "randomfuse": bool(self.options.randomfuse.value),
            "shell_rando": shell_rando,
            "conch_shell": bool(self.options.conch_shell.value),
            "crown_of_a_bleached_king": bool(self.options.crown_of_a_bleached_king.value),
            "remove_costumes": bool(self.options.remove_costumes.value),
            "trapamount": int(self.options.trapamount.value),
            "ngplus_bosses": bool(self.options.ngplus_bosses.value),
            "ngplus_slots": bool(self.options.ngplus_slots.value),
            "ngplus_stowaways": bool(self.options.ngplus_stowaways.value),
            "version_number": "0.6.0"
        }

        return slot_data

    @staticmethod
    def interpret_slot_data(slot_data: Dict[str, Any]) -> Dict[str, Any]:
        return slot_data
