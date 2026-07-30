import random
import time
from tkinter import *
from tkinter import ttk
import pandas as pd

#TURN_LANE_SIZE = 5
LANE_SIZE = 10
GREEN_TIME = 15 # Time for green light on active configuration
YELLOW_TIME = 5 # Time for yellow light
RENDER_GUI = False
#PED_CHANCE = 0.01 # Percent chance of a pedestrian spawning at each step

ped_chance = [0, 0.01] # Percent chance of a pedestrian spawning at each step
left_lane_size_options = [5, 10]
spawn_rate = [0.1, 0.2, 0.4]
safety_range = 2

## Defaults
rate_of_spawn = spawn_rate[1]
left_lane_size = left_lane_size_options[0]
directed_left = 1
spawn_affects_priority = 1
spawn_ped = ped_chance[0]

## User Inputs
def get_user_inputs():
    global rate_of_spawn, left_lane_size, directed_left, spawn_affects_priority, spawn_ped
    rate_of_spawn = spawn_rate[int(input("Select rate of spawn: 0: Low | 1: Medium | 2: High : "))]
    left_lane_size = left_lane_size_options[int(input("Select Left Turn Lane size: 0: 5 cars | 1: 10 cars : "))]
    directed_left = bool(int(input("Directed lefts?: 0: No | 1: Yes : ")))
    spawn_affects_priority = False
    if directed_left:
        spawn_affects_priority = bool(int(input("Adaptive Traffic Control?: 0: No | 1: Yes : ")))
    spawn_ped = ped_chance[int(input("Spawn Pedestrians?: 0: No | 1: Yes : "))]

def get_program_inputs(_rate_of_spawn:int, _left_lane_size:int, _directed_left:bool, _spawn_affects_priority:bool, _spawn_ped:int):
    global rate_of_spawn, left_lane_size, directed_left, spawn_affects_priority, spawn_ped
    rate_of_spawn = spawn_rate[_rate_of_spawn]
    left_lane_size = left_lane_size_options[_left_lane_size]
    directed_left = _directed_left
    spawn_affects_priority = _spawn_affects_priority
    spawn_ped = ped_chance[_spawn_ped]

# Collecting data for average times for each side of lanes
elapsed_times = []
east_times = []
east_left_turn_times = []
west_times = []
west_left_turn_times = []
north_times = []
north_left_turn_times = []
south_times = []
south_left_turn_times = []

# Initialize lanes

# Left/Right lanes
Rlanes = [] #Enter: 0, 1 | Exit: 2, 3
Llanes = [] #Enter: 0, 1 | Exit: 2, 3
for i in range(4):
    Rlanes.append([])
    Llanes.append([])
    for j in range(LANE_SIZE):
        Rlanes[i].append(0)
        Llanes[i].append(0)
# Up/Down lanes
Uplanes = [] #Enter: 0 | Exit: 1
Downlanes = [] #Enter: 0 | Exit: 1
for i in range(2):
    Uplanes.append([])
    Downlanes.append([])
    for j in range(LANE_SIZE):
        Uplanes[i].append(0)
        Downlanes[i].append(0)

# Left turn lanes
leftLanes = [] #0: right side, 1: up, 2: left, 3: down
for i in range(4):
    leftLanes.append([])
    for j in range(left_lane_size):
        leftLanes[i].append(0)

# Intersection
intersection = []
for _ in range(15): #3x5 grid with 15 indexes
    intersection.append(0)

class Car:
    def __init__(self, origin=None):
        self.time = 0
        self.color = random.choice(['green', 'blue', 'red', 'black', 'orange', 'yellow'])
        self.direction = self.set_direction()
        self.origin = origin
    
    def set_direction(self):
        direction = random.random()
        if (direction < 0.6): #Straight
            return 'straight'
        elif (direction < 0.8): #Left
            return 'right'
        else:
            return 'left'
    
    def get_direction(self):
        return self.direction

    def get_color(self):
        return self.color
    
    def get_origin(self):
        return self.origin
    
    def step(self):
        self.time += 1
    
    def get_time(self):
        return self.time

# Intersection Configuations:
# 0. South-North, North-South
# 1. East-West, West-East
# 2. East-West, East-North
# 3. West-East, West-South
# 4. North-South, North-East
# 5. South-North, South-West
# 6. All Red (Post-yellow transition)

class TrafficController:
    def __init__(self):
        self.__config_priorities = [0, 0, 0, 0, 0, 0] # priority value for each configuration
        self.__current_config = 0 # the intersection's current active configuration
        self.__green_time = GREEN_TIME # countdown for green light on active configuation
        self.__yellow_time = 0 # countdown for yellow light (configuation change)
        self.__ped_waiting_NS = False # a pedestrian is waiting to cross the intersection
        self.__ped_waiting_EW = False
        self.__ped_walking_NS = False # a pedestrian is walking through the intersection
        self.__ped_walking_EW = False

    def __set_next_config(self): # set the next configuration based on priorities
        if not directed_left: # skip left turn configurations if directed lefts are disabled
            self.__config_priorities[2] = 0
            self.__config_priorities[3] = 0
            self.__config_priorities[4] = 0
            self.__config_priorities[5] = 0
        max_priority_index = self.__config_priorities.index(max(self.__config_priorities))
        self.__current_config = max_priority_index # set the current configuration to the one with the highest priority
        self.__config_priorities[max_priority_index] = 0 # reset priority for the current configuration

    def __handle_cars(self):
        if self.__current_config == 0 or (directed_left == False and (self.__current_config == 4 or self.__current_config == 5)): # South-North, North-South
            NSLogic(self.__ped_walking_NS)
            SSLogic(self.__ped_walking_NS)
            NRLogic(self.__ped_walking_NS)
            SRLogic(self.__ped_walking_NS)
            MoveAll()

        elif self.__current_config == 1 or (directed_left == False and (self.__current_config == 2 or self.__current_config == 3)): # East-West, West-East
            ESLogic(self.__ped_walking_EW)
            WSLogic(self.__ped_walking_EW)
            ERLogic(self.__ped_walking_EW)
            WRLogic(self.__ped_walking_EW)
            MoveAll()

        elif self.__current_config == 2: # East-West, East-North
            ESLogic(self.__ped_walking_EW)
            ERLogic(self.__ped_walking_EW)
            ELLogic(self.__ped_walking_EW)
            MoveAll()
        
        elif self.__current_config == 3: # West-East, West-South
            WSLogic(self.__ped_walking_EW)
            WRLogic(self.__ped_walking_EW)
            WLLogic(self.__ped_walking_EW)
            MoveAll()
        
        elif self.__current_config == 4: # North-South, North-East
            NSLogic(self.__ped_waiting_NS)
            NRLogic(self.__ped_waiting_NS)
            NLLogic(self.__ped_waiting_NS)
            MoveAll()

        elif self.__current_config == 5: # South-North, South-West
            SSLogic(self.__ped_waiting_NS)
            SLLogic(self.__ped_waiting_NS)
            SRLogic(self.__ped_waiting_NS)
            MoveAll()

        elif self.__current_config == 6: # All Red (Post-yellow transition)
            MoveAll()

    def __handle_predestrians(self):
        # 1. Spawn pedestrians
        if self.__ped_waiting_EW != True and self.__ped_walking_EW != True and random.random() < spawn_ped:
            self.__ped_waiting_EW = True
            self.__config_priorities[1] += 10 # Increase priority for East-West/West-East configuration if a pedestrian is waiting
        if self.__ped_waiting_NS != True and self.__ped_walking_NS != True and random.random() < spawn_ped:
            self.__ped_waiting_NS = True
            self.__config_priorities[0] += 10 # Increase priority for North-South/South-North configuration if a pedestrian is waiting

        # 2. Permit pedestrians to walk if their respective configuration is active
        if self.__green_time == GREEN_TIME: # Transition pedestrians to walking only when the green light starts
            if self.__current_config == 0 and self.__ped_waiting_NS: # NS/SN configuration
                self.__ped_walking_NS = True
                self.__ped_waiting_NS = False # Reset waiting status
            if self.__current_config == 1 and self.__ped_waiting_EW: # EW/WE configuration
                self.__ped_walking_EW = True
                self.__ped_waiting_EW = False

        # 3. Transition pedestrians from walking when the green light is about to end
        if self.__green_time < 2: 
            self.__ped_walking_NS = False
            self.__ped_walking_EW = False
    
    def __handle_timing(self):
        if self.__green_time > 0: # CASE: GREEN LIGHT IS ACTIVE
            self.__green_time -= 1

            if self.__green_time == 0: # Transition to yellow light
                self.__yellow_time = YELLOW_TIME

        elif self.__yellow_time > 0: # CASE: YELLOW LIGHT IS ACTIVE
            self.__yellow_time -= 1

            if self.__yellow_time == 0:
                self.__current_config = 6 # Transition to all red transition configuration
            
        else: # CASE: LIGHT IS IN TRANSITION CONFIG
            self.__green_time = GREEN_TIME
            self.__set_next_config() # Set the next configuration based on priorities

    def get_config_priorities(self):
        return self.__config_priorities

    def increase_priority(self, target_config_index): # Function to increase the priority of a specific config (car spawns at compatible config)
        if 0 <= target_config_index < len(self.__config_priorities): # Check if the index is valid
            if not (target_config_index > 1 and not directed_left): # Skip left turn configurations if directed lefts are disabled
                if target_config_index != self.__current_config: # Avoid increasing priority for the current configuration
                    self.__config_priorities[target_config_index] += 1
        else:
            raise ValueError("Invalid configuration index: expected 0 to 3, got {}".format(target_config_index))
        
    def get_current_config(self):
        return self.__current_config
    
    def get_is_yellow(self): # If true, the config's lights are yellow. Otherwise, they are green. All non-config lights are red.
        return self.__yellow_time > 0
    
    def get_NS_ped_wait(self):
        return self.__ped_waiting_NS # Check if a pedestrian is waiting to cross North-South/South-North
    
    def get_EW_ped_wait(self):
        return self.__ped_waiting_EW # Check if a pedestrian is waiting to cross East-West/West-East
    
    def get_NS_ped_time(self): # Get the timer for NS/SN pedestrian crossing
        if self.__ped_walking_NS:
            return self.__green_time - 2
        else:
            return 0
        
    def get_EW_ped_time(self): # Get the timer for EW/WE pedestrian crossing
        if self.__ped_walking_EW:
            return self.__green_time - 2
        else:
            return 0
    
    def step(self): # Perform a single step in the traffic controller's logic. Handles timing and intersection logic, calling on lane logic functions.
        self.__handle_timing()
        self.__handle_predestrians()
        self.__handle_cars()

        for i in range(len(self.__config_priorities)): # Increment the priority of all configurations except the current one
            self.increase_priority(i)

# Lane Movements
def move_up_LR(): #Left/Right
    for i in range(2): #Right Lanes
        for j in range(LANE_SIZE - 1):
            if (Rlanes[i][j + 1] and Rlanes[i][j] == 0):
                if (Rlanes[i][j + 1].get_direction() != 'left' or j != left_lane_size - 2):
                    Rlanes[i][j] = Rlanes[i][j + 1]
                    Rlanes[i][j + 1] = 0
    for i in range(2): #Left Lanes
        for j in range(LANE_SIZE - 1):
            if (Llanes[i][j + 1] and Llanes[i][j] == 0):
                if (Llanes[i][j + 1].get_direction() != 'left' or j != left_lane_size - 2):
                    Llanes[i][j] = Llanes[i][j + 1]
                    Llanes[i][j + 1] = 0

def move_up_UD(): #Up/Down
    for i in range(LANE_SIZE - 1):
        #Up lane
        if (Uplanes[0][i + 1] and Uplanes[0][i] == 0):
            if (Uplanes[0][i + 1].get_direction() != 'left' or i != left_lane_size - 2):
                Uplanes[0][i] = Uplanes[0][i + 1]
                Uplanes[0][i + 1] = 0
        
        #Down lane
        if (Downlanes[0][i + 1] and Downlanes[0][i] == 0):
            if (Downlanes[0][i + 1].get_direction() != 'left' or i != left_lane_size - 2):
                Downlanes[0][i] = Downlanes[0][i + 1]
                Downlanes[0][i + 1] = 0

def move_up_Left_Turns():
    for lane in leftLanes:
        for i in range(left_lane_size - 1):
            if (lane[i + 1] and lane[i] == 0):
                lane[i] = lane[i + 1]
                lane[i + 1] = 0

def move_leaving_lanes():
    #Leaving Intersection
    for i in range(2):
        for j in range(LANE_SIZE - 1):
            Rlanes[i + 2][LANE_SIZE - 1 - j] = Rlanes[i + 2][LANE_SIZE - 2 - j]
            Rlanes[i + 2][LANE_SIZE - 2 - j] = 0 
            Llanes[i + 2][LANE_SIZE - 1 - j] = Llanes[i + 2][LANE_SIZE - 2 - j]
            Llanes[i + 2][LANE_SIZE - 2 - j] = 0
    for i in range(LANE_SIZE - 1):
        Uplanes[1][LANE_SIZE - 1 - i] = Uplanes[1][LANE_SIZE - 2 - i]
        Uplanes[1][LANE_SIZE - 2 - i] = 0
        Downlanes[1][LANE_SIZE - 1 - i] = Downlanes[1][LANE_SIZE - 2 - i]
        Downlanes[1][LANE_SIZE - 2 - i] = 0

def spawn(spawnrate, tc: TrafficController):
    #Code for spawning in cars at each lane
    for i in range(4):
        if (random.random() < spawnrate):
            if (i == 0): #Right side (East)
                car = Car('east')
                # Distribute cars based on their direction
                if car.get_direction() == 'left':
                    # Left turners go in lane 1 (middle lane for east)
                    if (Rlanes[1][LANE_SIZE - 1] == 0):
                        Rlanes[1][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(2)  # Config 2: East-West, East-North (allows left from east)
                elif car.get_direction() == 'straight':
                    # Straight movers can go in lane 0 (right lane) or lane 1 (middle lane)
                    if (Rlanes[0][LANE_SIZE - 1] == 0):
                        Rlanes[0][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(1)  # Config 1: East-West, West-East
                    elif (Rlanes[1][LANE_SIZE - 1] == 0):
                        Rlanes[1][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(1)  # Config 1: East-West, West-East
                elif car.get_direction() == 'right':
                    # Right turners go in lane 0 (right lane for east)
                    if (Rlanes[0][LANE_SIZE - 1] == 0):
                        Rlanes[0][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(1)  # Config 1: allows right turns from east
                        
            elif (i == 1): #Up side (North)
                car = Car('north')
                if (Uplanes[0][LANE_SIZE - 1] == 0):
                    Uplanes[0][LANE_SIZE - 1] = car
                    # Increase priority based on car's intended direction
                    if car.get_direction() == 'straight':
                        if spawn_affects_priority:
                            tc.increase_priority(0)  # Config 0: North-South, South-North
                    elif car.get_direction() == 'right':
                        if spawn_affects_priority:
                            tc.increase_priority(0)  # Config 0: allows right turns from north
                    elif car.get_direction() == 'left':
                        if spawn_affects_priority:
                            tc.increase_priority(4)  # Config 4: North-South, North-East (allows left from north)

            elif (i == 2): #Left side (West)
                car = Car('west')
                # Distribute cars based on their direction
                if car.get_direction() == 'left':
                    # Left turners go in lane 1 (middle lane for west)
                    if (Llanes[1][LANE_SIZE - 1] == 0):
                        Llanes[1][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(3)  # Config 3: West-East, West-South (allows left from west)
                elif car.get_direction() == 'straight':
                    # Straight movers can go in lane 0 (right lane) or lane 1 (middle lane)
                    if (Llanes[0][LANE_SIZE - 1] == 0):
                        Llanes[0][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(1)  # Config 1: East-West, West-East
                    elif (Llanes[1][LANE_SIZE - 1] == 0):
                        Llanes[1][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(1)  # Config 1: East-West, West-East
                elif car.get_direction() == 'right':
                    # Right turners go in lane 0 (right lane for west)
                    if (Llanes[0][LANE_SIZE - 1] == 0):
                        Llanes[0][LANE_SIZE - 1] = car
                        if spawn_affects_priority:
                            tc.increase_priority(1)  # Config 1: allows right turns from west
                        
            elif (i == 3): #Down side (South)
                car = Car('south')
                if (Downlanes[0][LANE_SIZE - 1] == 0):
                    Downlanes[0][LANE_SIZE - 1] = car
                    # Increase priority based on car's intended direction
                    if car.get_direction() == 'straight':
                        if spawn_affects_priority:
                            tc.increase_priority(0)  # Config 0: South-North, North-South
                    elif car.get_direction() == 'right':
                        if spawn_affects_priority:
                            tc.increase_priority(0)  # Config 0: allows right turns from south
                    elif car.get_direction() == 'left':
                        if spawn_affects_priority:
                            tc.increase_priority(5)  # Config 5: South-North, South-West (allows left from south)

def move_into_left_lane(): #For all sides
    #Right side lane (East) - check both lanes for left turners
    for lane_idx in [0, 1]:
        if (Rlanes[lane_idx][left_lane_size - 1] != 0):
            if (Rlanes[lane_idx][left_lane_size - 1].get_direction() == 'left' and leftLanes[0][left_lane_size - 1] == 0):
                leftLanes[0][left_lane_size - 1] = Rlanes[lane_idx][left_lane_size - 1]
                Rlanes[lane_idx][left_lane_size - 1] = 0
                break
    #Up side lane (North)
    if (Uplanes[0][left_lane_size - 1] != 0):
        if (Uplanes[0][left_lane_size - 1].get_direction() == 'left' and leftLanes[1][left_lane_size - 1] == 0):
            leftLanes[1][left_lane_size - 1] = Uplanes[0][left_lane_size - 1]
            Uplanes[0][left_lane_size - 1] = 0
    #Left side lane (West) - check both lanes for left turners
    for lane_idx in [0, 1]:
        if (Llanes[lane_idx][left_lane_size - 1] != 0):
            if (Llanes[lane_idx][left_lane_size - 1].get_direction() == 'left' and leftLanes[2][left_lane_size - 1] == 0):
                leftLanes[2][left_lane_size - 1] = Llanes[lane_idx][left_lane_size - 1]
                Llanes[lane_idx][left_lane_size - 1] = 0
                break
    #Down side lane (South)
    if (Downlanes[0][left_lane_size - 1] != 0):
        if (Downlanes[0][left_lane_size - 1].get_direction() == 'left' and leftLanes[3][left_lane_size - 1] == 0):
            leftLanes[3][left_lane_size - 1] = Downlanes[0][left_lane_size - 1]
            Downlanes[0][left_lane_size - 1] = 0

def display_lanes():
    print("Right")
    for i in range(4):
        for j in range(LANE_SIZE):
            print(Rlanes[i][j], sep = '', end = '')
        print()
    print("\n")
    print("Left")
    for i in range(4):
        for j in range(LANE_SIZE):
            print(Llanes[i][j], sep = '', end = '')
        print()
    print("\n")
    print("Up")
    for i in range(2):
        for j in range(LANE_SIZE):
            print(Uplanes[i][j], sep = '', end = '')
        print()
    print("\n")
    for i in range(2):
        for j in range(LANE_SIZE):
            print(Downlanes[i][j], sep = '', end = '')
        print()
    print("\n")
    print("Left Turn Lanes:")
    for i in range(4):
        print(f"{i}: ", end = "")
        for j in range(left_lane_size):
            if (leftLanes[i][j] != 0):
                print(1, sep = "", end = "")
            else:
                print(0, sep = "", end = "")
        print()

# This class was constructed using GitHub Copilot using the Sonnet 4 model.
# A version of this project with a 100% non-AI implementation is available
# in the TrafficLights_simpleGUI.py file. 
class SimulationGUI: 
    def __init__(self):
        self.root = Tk()
        self.root.title("Traffic Light Simulation")
        
        # Create main frame
        main_frame = Frame(self.root)
        main_frame.pack(pady=10)
        
        # Create canvas
        self.canvas = Canvas(main_frame, width=575, height=625, bg="lightgreen")
        self.canvas.pack()
        
        # Create control frame
        control_frame = Frame(self.root)
        control_frame.pack(pady=10)
        
        # Control variables
        self.is_running = False
        self.speed = 500  # milliseconds between updates
        
        # Create control buttons
        self.play_pause_btn = Button(control_frame, text="Play", command=self.toggle_play_pause)
        self.play_pause_btn.pack(side=LEFT, padx=5)
        
        Button(control_frame, text="Reset", command=self.reset_simulation).pack(side=LEFT, padx=5)
        
        # Speed control
        Label(control_frame, text="Speed:").pack(side=LEFT, padx=5)
        self.speed_scale = Scale(control_frame, from_=1, to=200, orient=HORIZONTAL, 
                               command=self.update_speed, length=200)
        self.speed_scale.set(190)  # Default to 9 (100ms)
        self.speed_scale.pack(side=LEFT, padx=5)
        
        # Stats display
        self.stats_label = Label(self.root, text="Time: 0 | Cars processed: 0 | Priorities: [0, 0, 0, 0, 0, 0]", 
                               font=("Arial", 10))
        self.stats_label.pack(pady=5)
        
        # Initialize simulation variables
        self.time = 0
        self.tc = None
        self.simulation_step_duration = 10000
        self.after_id = None
        
    def toggle_play_pause(self):
        if self.is_running:
            self.pause_simulation()
        else:
            self.start_simulation()
    
    def start_simulation(self):
        if self.tc is None:
            self.tc = TrafficController()
        self.is_running = True
        self.play_pause_btn.config(text="Pause")
        self.update_simulation()
    
    def pause_simulation(self):
        self.is_running = False
        self.play_pause_btn.config(text="Play")
        if self.after_id:
            self.root.after_cancel(self.after_id)
    
    def reset_simulation(self):
        self.pause_simulation()
        self.time = 0
        self.tc = TrafficController()
        # Reset all lanes
        global Rlanes, Llanes, Uplanes, Downlanes, leftLanes, elapsed_times
        global east_times, east_left_turn_times, west_times, west_left_turn_times
        global north_times, north_left_turn_times, south_times, south_left_turn_times
        
        # Reset lanes
        for i in range(4):
            for j in range(LANE_SIZE):
                Rlanes[i][j] = 0
                Llanes[i][j] = 0
        for i in range(2):
            for j in range(LANE_SIZE):
                Uplanes[i][j] = 0
                Downlanes[i][j] = 0
        for i in range(4):
            for j in range(left_lane_size):
                leftLanes[i][j] = 0
        
        # Reset timing data
        elapsed_times.clear()
        east_times.clear()
        east_left_turn_times.clear()
        west_times.clear()
        west_left_turn_times.clear()
        north_times.clear()
        north_left_turn_times.clear()
        south_times.clear()
        south_left_turn_times.clear()
        
        self.update_display()
    
    def update_speed(self, value):
        # Convert speed scale (1-20) to milliseconds (2000-100)
        # Higher scale value = faster speed = lower delay
        speed_value = int(value)
        self.speed = 1000 - (speed_value * 5)  # Maps 1->1000ms, 20->100ms
        if self.speed <= 0:
            self.speed = 5

    def update_simulation(self):
        if not self.is_running or self.time >= self.simulation_step_duration:
            if self.time >= self.simulation_step_duration:
                self.show_final_stats()
            return
        
        # Run one simulation step
        self.tc.step()
        spawn(rate_of_spawn, self.tc)
        incrementTime()
        self.time += 1
        
        # Update display
        self.update_display()
        
        # Update stats
        cars_processed = len(elapsed_times)
        current_priorities = self.tc.get_config_priorities()
        self.stats_label.config(text=f"Time: {self.time} | Cars processed: {cars_processed} | Priorities: {current_priorities}")
        
        # Schedule next update
        self.after_id = self.root.after(self.speed, self.update_simulation)
    
    def draw_traffic_lights(self):
        """Draw traffic lights for each direction based on current configuration"""
        config = self.tc.get_current_config() if self.tc else 0
        is_yellow = self.tc.get_is_yellow() if self.tc else False
        
        # Define light positions (x, y) for each direction - positioned near their respective lanes
        # North lights (south of north lanes, positioned for north-bound traffic)
        north_lights = (10.5 * 25, 10.5 * 25)
        # South lights (north of south lanes, positioned for south-bound traffic) 
        south_lights = (12.5 * 25, 14.5 * 25)
        # East lights (west of east lanes, positioned for east-bound traffic) - swapped position
        east_lights = (12.5 * 25, 11.5 * 25)
        # West lights (east of west lanes, positioned for west-bound traffic) - swapped position
        west_lights = (10.5 * 25, 13.5 * 25)
        
        # Left turn signal positions (when directed_left is True) - positioned near left turn lanes
        north_left_lights = (11.5 * 25, 10.5 * 25)  # Right of north main signal (for left turn to east)
        south_left_lights = (11.5 * 25, 14.5 * 25)  # Left of south main signal (for left turn to west)
        east_left_lights = (12.5 * 25, 12.5 * 25)   # Updated to match new east position
        west_left_lights = (10.5 * 25, 12.5 * 25)    # Updated to match new west position
        
        # Determine which directions have green/yellow lights based on configuration
        green_directions = []
        green_left_directions = []
        
        if config == 0:  # South-North, North-South
            green_directions = ['north', 'south']
        elif config == 1:  # East-West, West-East
            green_directions = ['east', 'west']
        elif config == 2:  # East-West, East-North
            green_directions = ['east']
            if directed_left:
                green_left_directions = ['east']
        elif config == 3:  # West-East, West-South
            green_directions = ['west']
            if directed_left:
                green_left_directions = ['west']
        elif config == 4:  # North-South, North-East
            green_directions = ['north']
            if directed_left:
                green_left_directions = ['north']
        elif config == 5:  # South-North, South-West
            green_directions = ['south']
            if directed_left:
                green_left_directions = ['south']
        # config 6 (All Red) has no green directions
        
        # Draw main traffic lights for each direction
        directions = [
            ('north', north_lights),
            ('south', south_lights), 
            ('east', east_lights),
            ('west', west_lights)
        ]
        
        for direction, (x, y) in directions:
            if direction in green_directions:
                color = 'yellow' if is_yellow else 'green'
            else:
                color = 'red'
            
            # Draw traffic light background
            self.canvas.create_rectangle(x-8, y-12, x+8, y+12, fill='black', outline='black')
            
            # Draw three light circles
            red_color = 'red' if color == 'red' else 'darkred'
            yellow_color = 'yellow' if color == 'yellow' else 'goldenrod4'
            green_color = 'lime' if color == 'green' else 'darkgreen'
            
            self.canvas.create_oval(x-6, y-10, x-2, y-6, fill=red_color, outline='black')
            self.canvas.create_oval(x-6, y-4, x-2, y, fill=yellow_color, outline='black')
            self.canvas.create_oval(x-6, y+2, x-2, y+6, fill=green_color, outline='black')
        
        # Draw left turn signals when directed_left is enabled
        if directed_left:
            left_directions = [
                ('north', north_left_lights),
                ('south', south_left_lights),
                ('east', east_left_lights),
                ('west', west_left_lights)
            ]
            
            for direction, (x, y) in left_directions:
                if direction in green_left_directions:
                    left_color = 'yellow' if is_yellow else 'lime'
                else:
                    left_color = 'red'
                
                # Draw left turn signal background (smaller than main signals)
                self.canvas.create_rectangle(x-6, y-8, x+6, y+8, fill='black', outline='black')
                
                # Draw left turn arrow
                if left_color == 'lime':
                    arrow_color = 'lime'
                elif left_color == 'yellow':
                    arrow_color = 'yellow'
                else:
                    arrow_color = 'darkred'
                
                # Draw a simple left arrow (triangle pointing left)
                if direction == 'north':  # Arrow points left (east) from north's perspective
                    self.canvas.create_polygon(x+4, y, x-2, y-4, x-2, y+4, fill=arrow_color, outline='black')
                elif direction == 'south':  # Arrow points left (west) from south's perspective
                    self.canvas.create_polygon(x-4, y, x+2, y-4, x+2, y+4, fill=arrow_color, outline='black')
                elif direction == 'east':  # Arrow points left (south) - swapped direction
                    self.canvas.create_polygon(x, y+4, x-4, y-2, x+4, y-2, fill=arrow_color, outline='black')
                elif direction == 'west':  # Arrow points left (north) - swapped direction
                    self.canvas.create_polygon(x, y-4, x-4, y+2, x+4, y+2, fill=arrow_color, outline='black')

        # Draw pedestrian walk/stop signs
        self.draw_pedestrian_signals()

    def draw_pedestrian_signals(self):
        """Draw pedestrian walk/stop signs in the NW and SW corners"""
        if not self.tc or not spawn_ped:
            return
            
        ns_ped_time = self.tc.get_NS_ped_time()
        ew_ped_time = self.tc.get_EW_ped_time()
        
        # NW Corner - NS Pedestrians (North-South crossing)
        nw_x, nw_y = 7.5 * 25, 8.34 * 25
        if ns_ped_time > 0:
            # Active crossing - blue background with white time
            self.canvas.create_rectangle(nw_x, nw_y, nw_x + 50, nw_y + 30, fill='blue', outline='black', width=2)
            self.canvas.create_text(nw_x + 25, nw_y + 15, text=f"WALK\n{ns_ped_time}", fill="white", font=("Arial", "8", "bold"))
        else:
            # Inactive - red background with stop text
            self.canvas.create_rectangle(nw_x, nw_y, nw_x + 50, nw_y + 30, fill='red', outline='black', width=2)
            self.canvas.create_text(nw_x + 25, nw_y + 15, text="NS/SN", fill="white", font=("Arial", "10", "bold"))
        
        # SW Corner - EW Pedestrians (East-West crossing)
        sw_x, sw_y = 7.5 * 25, 15.34 * 25
        if ew_ped_time > 0:
            # Active crossing - blue background with white time
            self.canvas.create_rectangle(sw_x, sw_y, sw_x + 50, sw_y + 30, fill='blue', outline='black', width=2)
            self.canvas.create_text(sw_x + 25, sw_y + 15, text=f"WALK\n{ew_ped_time}", fill="white", font=("Arial", "8", "bold"))
        else:
            # Inactive - red background with stop text
            self.canvas.create_rectangle(sw_x, sw_y, sw_x + 50, sw_y + 30, fill='red', outline='black', width=2)
            self.canvas.create_text(sw_x + 25, sw_y + 15, text="EW/WE", fill="white", font=("Arial", "10", "bold"))

    def update_display(self):
        # Clear canvas
        self.canvas.delete("all")
        
        # Draw roads
        for i in range(2):
            self.canvas.create_rectangle(10 * 25 + (50 * i), 0, 11 * 25 + (50 * i), 25* 25, fill = "grey", outline = "")
        for i in range(2):
            self.canvas.create_rectangle(0, 10 * 25 + (i * 75), 23 * 25, 12 * 25 + (i * 75), fill = "grey", outline = "")
        self.canvas.create_rectangle(10 * 25 - (25 * left_lane_size), 13 * 25, 13* 25 + (25 * left_lane_size), 12 * 25, fill = "grey", outline = "")
        self.canvas.create_rectangle(11 * 25, 10 * 25 - (25 * left_lane_size), 12 * 25, 15 * 25 + (25 * left_lane_size), fill = "grey", outline = "")
        
        # Draw cars in right side lanes
        for i in range(2):
            for j in range(LANE_SIZE):
                if (Rlanes[i][j] != 0):
                    x, y = (13 + j) * 25, (10 + i) * 25
                    self.canvas.create_rectangle(x, y, x + 25, y + 25, fill = Rlanes[i][j].get_color(), outline = "black")
                    # Add direction letter for cars from east
                    direction_letter = self.get_direction_letter(Rlanes[i][j])
                    self.canvas.create_text(x + 12.5, y + 12.5, text=direction_letter, fill="white", font=("Arial", "10", "bold"))
        for i in range(2):
            for j in range(LANE_SIZE):
                if (Rlanes[i + 2][j] != 0):
                    x, y = (13 + j) * 25, (13 + i) * 25
                    self.canvas.create_rectangle(x, y, x + 25, y + 25, fill = Rlanes[i + 2][j].get_color(), outline = "black")

        # Draw cars in up lanes
        for i in range(2):
            for j in range(LANE_SIZE):
                if (Uplanes[i][j] != 0):
                    x, y = 10 * 25 + (50 * i), 10 * 25 - (25 * j)
                    self.canvas.create_rectangle(x, y - 25, x + 25, y, fill = Uplanes[i][j].get_color(), outline = "black")
                    # Add direction letter for cars from north
                    direction_letter = self.get_direction_letter(Uplanes[i][j])
                    self.canvas.create_text(x + 12.5, y - 12.5, text=direction_letter, fill="white", font=("Arial", "10", "bold"))

        # Draw cars in left lanes
        for i in range(2):
            for j in range(LANE_SIZE):
                if (Llanes[i][j] != 0):
                    x, y = 10 * 25 - (25 * j), 15 * 25 - (25 * i)
                    self.canvas.create_rectangle(x - 25, y - 25, x, y, fill = Llanes[i][j].get_color(), outline = "black")
                    # Add direction letter for cars from west
                    direction_letter = self.get_direction_letter(Llanes[i][j])
                    self.canvas.create_text(x - 12.5, y - 12.5, text=direction_letter, fill="white", font=("Arial", "10", "bold"))
        for i in range(2):
            for j in range(LANE_SIZE):
                if (Llanes[i + 2][j] != 0):
                    x, y = 9 * 25 - (25 * j), 12 * 25 - (25 * i)
                    self.canvas.create_rectangle(x - 25, y - 25, x, y, fill = Llanes[i + 2][j].get_color(), outline = "black")

        # Draw cars in bottom lanes
        for i in range(2):
            for j in range(LANE_SIZE):
                if (Downlanes[i][j] != 0):
                    x, y = 12 * 25 - (50 * i), 15 * 25 + (25 * j)
                    self.canvas.create_rectangle(x, y, x + 25, y + 25, fill = Downlanes[i][j].get_color(), outline = "black")
                    # Add direction letter for cars from south
                    direction_letter = self.get_direction_letter(Downlanes[i][j])
                    self.canvas.create_text(x + 12.5, y + 12.5, text=direction_letter, fill="white", font=("Arial", "10", "bold"))

        # Draw cars in left turn lanes
        for i in range(left_lane_size): #Right side
            if (leftLanes[0][i] != 0):
                x, y = 13 * 25 + (i * 25), 13 * 25
                self.canvas.create_rectangle(x, y - 25, x + 25, y, fill = leftLanes[0][i].get_color(), outline = "black")
                # Cars in east left turn lane go south (left turn from east goes south)
                self.canvas.create_text(x + 12.5, y - 12.5, text="S", fill="white", font=("Arial", "10", "bold"))
        for i in range(left_lane_size): #Up side
            if (leftLanes[1][i] != 0):
                x, y = 11 * 25, 10 * 25 - (25 * i)
                self.canvas.create_rectangle(x, y - 25, x + 25, y, fill = leftLanes[1][i].get_color(), outline = "black")
                # Cars in north left turn lane go east
                self.canvas.create_text(x + 12.5, y - 12.5, text="E", fill="white", font=("Arial", "10", "bold"))
        for i in range(left_lane_size): #Left side
            if (leftLanes[2][i] != 0):
                x, y = 10 * 25 - (25 * i), 13 * 25
                self.canvas.create_rectangle(x - 25, y - 25, x, y, fill = leftLanes[2][i].get_color(), outline = "black")
                # Cars in west left turn lane go north (left turn from west goes north)
                self.canvas.create_text(x - 12.5, y - 12.5, text="N", fill="white", font=("Arial", "10", "bold"))
        for i in range(left_lane_size): #Down side
            if (leftLanes[3][i] != 0):
                x, y = 11 * 25, 15 * 25 + (25 * i)
                self.canvas.create_rectangle(x, y, x + 25, y + 25, fill = leftLanes[3][i].get_color(), outline = "black")
                # Cars in south left turn lane go west
                self.canvas.create_text(x + 12.5, y + 12.5, text="W", fill="white", font=("Arial", "10", "bold"))
        
        # Draw traffic lights
        if self.tc:
            self.draw_traffic_lights()
    
    def get_direction_letter(self, car):
        """Get the letter representing where the car wants to go based on its turn direction and origin"""
        direction = car.get_direction()
        origin = car.get_origin()
        
        if origin == 'east':
            if direction == 'straight':
                return 'W'  # Going west
            elif direction == 'right':
                return 'N'  # Turning right goes north
            elif direction == 'left':
                return 'S'  # Turning left goes south
        elif origin == 'west':
            if direction == 'straight':
                return 'E'  # Going east
            elif direction == 'right':
                return 'S'  # Turning right goes south
            elif direction == 'left':
                return 'N'  # Turning left goes north
        elif origin == 'north':
            if direction == 'straight':
                return 'S'  # Going south
            elif direction == 'right':
                return 'W'  # Turning right goes west
            elif direction == 'left':
                return 'E'  # Turning left goes east
        elif origin == 'south':
            if direction == 'straight':
                return 'N'  # Going north
            elif direction == 'right':
                return 'E'  # Turning right goes east
            elif direction == 'left':
                return 'W'  # Turning left goes west
        
        return '?'  # Fallback
    def show_final_stats(self):
        self.pause_simulation()
        stats_window = Toplevel(self.root)
        stats_window.title("Simulation Results")
        stats_window.geometry("400x300")
        
        if elapsed_times:
            stats_text = f"""Simulation Complete!

Average time: {sum(elapsed_times) / len(elapsed_times):.2f} time steps
Throughput: {len(elapsed_times)} cars
Longest intersection time: {max(elapsed_times)} time steps
Shortest intersection time: {min(elapsed_times)} time steps

Direction-specific averages:
East Main: {sum(east_times) / len(east_times):.2f} steps ({len(east_times)} cars)
East Left: {sum(east_left_turn_times) / len(east_left_turn_times):.2f} steps ({len(east_left_turn_times)} cars)
West Main: {sum(west_times) / len(west_times):.2f} steps ({len(west_times)} cars)
West Left: {sum(west_left_turn_times) / len(west_left_turn_times):.2f} steps ({len(west_left_turn_times)} cars)
North Main: {sum(north_times) / len(north_times):.2f} steps ({len(north_times)} cars)
North Left: {sum(north_left_turn_times) / len(north_left_turn_times):.2f} steps ({len(north_left_turn_times)} cars)
South Main: {sum(south_times) / len(south_times):.2f} steps ({len(south_times)} cars)
South Left: {sum(south_left_turn_times) / len(south_left_turn_times):.2f} steps ({len(south_left_turn_times)} cars)
"""
        else:
            stats_text = "No cars processed during simulation."
        
        Label(stats_window, text=stats_text, justify=LEFT, font=("Courier", 10)).pack(pady=20)
        Button(stats_window, text="Close", command=stats_window.destroy).pack()
    
    def run(self):
        self.update_display()  # Initial display
        self.root.mainloop()
    
# Street Intersection logic
def isSafeForLeftTurn(lane):
    safe = True
    for i in range(safety_range):
        if (lane[i] != 0):
            safe = False
    return safe

# North lane logic
def NRLogic(ped: bool): #North lane Turning rightc
    if (not ped): #No pedestrians are going
        if (Uplanes[0][0] != 0): #Car is present
            if (Uplanes[0][0].get_direction() == 'right'):
                elapsed_times.append(Uplanes[0][0].get_time())
                north_times.append(Uplanes[0][0].get_time())
                Llanes[3][0] = Uplanes[0][0] #Move to exit lane of left side
                Uplanes[0][0] = 0

def NSLogic(ped: bool):
    if (Uplanes[0][0] != 0): #Car is present
        if (Uplanes[0][0].get_direction() == 'straight'):
            elapsed_times.append(Uplanes[0][0].get_time())
            north_times.append(Uplanes[0][0].get_time())
            Downlanes[1][0] = Uplanes[0][0]
            Uplanes[0][0] = 0
    if (leftLanes[1][0] != 0 and directed_left == False):
            # North left turn needs to check oncoming traffic from South (Downlanes[0])
            if (isSafeForLeftTurn(Downlanes[0]) and (not ped)):
                elapsed_times.append(leftLanes[1][0].get_time())
                north_left_turn_times.append(leftLanes[1][0].get_time())
                Rlanes[2][0] = leftLanes[1][0]
                leftLanes[1][0] = 0
            
def NLLogic(ped: bool):
    if (directed_left == True): #Protected left, no conditions needed to check
        if (leftLanes[1][0] != 0):
            elapsed_times.append(leftLanes[1][0].get_time())
            north_left_turn_times.append(leftLanes[1][0].get_time())
            Rlanes[2][0] = leftLanes[1][0]
            leftLanes[1][0] = 0

# South lane logic
def SRLogic(ped: bool):
    if (not ped): #No pedestrians are going
        if (Downlanes[0][0] != 0): #Car is present
            if (Downlanes[0][0].get_direction() == 'right'):
                elapsed_times.append(Downlanes[0][0].get_time())
                south_times.append(Downlanes[0][0].get_time())
                Rlanes[3][0] = Downlanes[0][0] #Move to exit lane of right side
                Downlanes[0][0] = 0

def SSLogic(ped: bool):
    if (Downlanes[0][0] != 0): #Car is present
        if (Downlanes[0][0].get_direction() == 'straight'):
            elapsed_times.append(Downlanes[0][0].get_time())
            south_times.append(Downlanes[0][0].get_time())
            Uplanes[1][0] = Downlanes[0][0]
            Downlanes[0][0] = 0
    if (leftLanes[3][0] != 0 and directed_left == False):
            # South left turn needs to check oncoming traffic from North (Uplanes[0])
            if (isSafeForLeftTurn(Uplanes[0]) and (not ped)):
                elapsed_times.append(leftLanes[3][0].get_time())
                south_left_turn_times.append(leftLanes[3][0].get_time())
                Llanes[2][0] = leftLanes[3][0]
                leftLanes[3][0] = 0

def SLLogic(ped: bool):
    if (directed_left == True): #Protected left, no conditions needed to check
        if (leftLanes[3][0] != 0):
            elapsed_times.append(leftLanes[3][0].get_time())
            south_left_turn_times.append(leftLanes[3][0].get_time())
            Llanes[2][0] = leftLanes[3][0]
            leftLanes[3][0] = 0

# East lane logic
def ERLogic(ped: bool):
    if (not ped):
        if (Rlanes[0][0] != 0):
            if (Rlanes[0][0].get_direction() == 'right'):
                elapsed_times.append(Rlanes[0][0].get_time())
                east_times.append(Rlanes[0][0].get_time())
                Uplanes[1][0] = Rlanes[0][0]
                Rlanes[0][0] = 0

def ESLogic(ped: bool):
    if (directed_left == False and leftLanes[0][0] != 0):
        # East left turn needs to check oncoming traffic from West (both Llanes[0] and Llanes[1])
        if (isSafeForLeftTurn(Llanes[0]) and isSafeForLeftTurn(Llanes[1]) and (not ped)):
            elapsed_times.append(leftLanes[0][0].get_time())
            east_left_turn_times.append(leftLanes[0][0].get_time())
            Downlanes[1][0] = leftLanes[0][0]
            leftLanes[0][0] = 0
    if (Rlanes[0][0] != 0): #First lane
        if (Rlanes[0][0].get_direction() == 'straight'):
            elapsed_times.append(Rlanes[0][0].get_time())
            east_times.append(Rlanes[0][0].get_time())
            Llanes[3][0] = Rlanes[0][0]
            Rlanes[0][0] = 0
    if (Rlanes[1][0] != 0): #Second lane
        if (Rlanes[1][0].get_direction() == 'straight'):
            elapsed_times.append(Rlanes[1][0].get_time())
            east_times.append(Rlanes[1][0].get_time())
            Llanes[2][0] = Rlanes[1][0]
            Rlanes[1][0] = 0

def ELLogic(ped: bool):
    if (directed_left == True):
        if (leftLanes[0][0] != 0):
            elapsed_times.append(leftLanes[0][0].get_time())
            east_left_turn_times.append(leftLanes[0][0].get_time())
            Downlanes[1][0] = leftLanes[0][0]
            leftLanes[0][0] = 0

# West lane logic
def WRLogic(ped: bool):
    if (not ped):
        if (Llanes[0][0] != 0):
            if (Llanes[0][0].get_direction() == 'right'):
                elapsed_times.append(Llanes[0][0].get_time())
                west_times.append(Llanes[0][0].get_time())
                Downlanes[1][0] = Llanes[0][0]
                Llanes[0][0] = 0

def WSLogic(ped: bool):
    if (directed_left == False and leftLanes[2][0] != 0):
        # West left turn needs to check oncoming traffic from East (both Rlanes[0] and Rlanes[1])
        if (isSafeForLeftTurn(Rlanes[0]) and isSafeForLeftTurn(Rlanes[1]) and (not ped)):
            elapsed_times.append(leftLanes[2][0].get_time())
            west_left_turn_times.append(leftLanes[2][0].get_time())
            Uplanes[1][0] = leftLanes[2][0]
            leftLanes[2][0] = 0
    if (Llanes[0][0] != 0): #First lane
        if (Llanes[0][0].get_direction() == 'straight'):
            elapsed_times.append(Llanes[0][0].get_time())
            west_times.append(Llanes[0][0].get_time())
            Rlanes[3][0] = Llanes[0][0]
            Llanes[0][0] = 0
    if (Llanes[1][0] != 0):
        if (Llanes[1][0].get_direction() == 'straight'):
            elapsed_times.append(Llanes[1][0].get_time())
            west_times.append(Llanes[1][0].get_time())
            Rlanes[2][0] = Llanes[1][0]
            Llanes[1][0] = 0

def WLLogic(ped: bool):
    if (directed_left == True):
        if (leftLanes[2][0] != 0):
            elapsed_times.append(leftLanes[2][0].get_time())
            west_left_turn_times.append(leftLanes[2][0].get_time())
            Uplanes[1][0] = leftLanes[2][0]
            leftLanes[2][0] = 0

# Non-intersection movement
def MoveAll():
    move_leaving_lanes()
    move_into_left_lane()
    move_up_LR()
    move_up_UD()
    move_up_Left_Turns()
    
def incrementTime(): # Step time for all cars
    #Right side
    for i in range(2):
        for j in range(LANE_SIZE):
            if (Rlanes[i][j] != 0):
                Rlanes[i][j].step()
    #Up side
    for i in range(LANE_SIZE):
        if (Uplanes[0][i] != 0):
            Uplanes[0][i].step()
    #Left side
    for i in range(2):
        for j in range(LANE_SIZE):
            if (Llanes[i][j] != 0):
                Llanes[i][j].step()
    #Down side
    for i in range(LANE_SIZE):
        if (Downlanes[0][i] != 0):
            Downlanes[0][i].step()
    #Left turn lanes
    for lane in leftLanes:
        for i in range(left_lane_size):
            if (lane[i] != 0):
                lane[i].step()

# Function to render cars leaving the intersection
def showleaving():
    lanes = ('Right:', 'Up:', 'Left:', 'Down:')
    #Right lanes
    print("Right:")
    for i in range(2):
        for j in range(LANE_SIZE):
            if (Rlanes[i + 2][j] != 0):
                print(1, sep = "", end = "")
            else:
                print(0, sep = "", end = "")
        print()
    #Up lane
    print("Up:")
    for i in range(LANE_SIZE):
        if (Uplanes[1][i] != 0):
            print(1, sep = "", end = "")
        else:
            print(0, sep = "", end = "")
    print()
    #Left lanes
    print("Left:")
    for i in range(2):
        for j in range(LANE_SIZE):
            if (Llanes[i + 2][j] != 0):
                print(1, sep = "", end = "")
            else:
                print(0, sep = "", end = "")
        print()
    #Down lane
    print("Down:")
    for i in range(LANE_SIZE):
        if (Downlanes[1][i] != 0):
            print(1, sep = "", end = "")
        else:
            print(0, sep = "", end = "")
    print()

def queueLength():
    print()

# Functions for displaying results
def showTimes():
    #print("Elapsed Times")
    #for time in elapsed_times:
    #    print(time, sep = "", end = " ")
    print("\nAverage time: ")
    print(sum(elapsed_times) / len(elapsed_times))
    print(f"Throughput: {len(elapsed_times)} cars")
    print(f"Longest intersection time: {max(elapsed_times)} time steps")
    print(f"Shortest intersection time: {min(elapsed_times)} time steps\n")

def eastWaitTimes():
    print("East Average Wait Time:")
    print(f"Main Lanes: {round(sum(east_times) / len(east_times), 2)} time steps")
    print(f"Left Turn Lane: {round(sum(east_left_turn_times) / len(east_left_turn_times), 2)} time steps\n")

def westWaitTimes():
    print("West Average Wait Time:")
    print(f"Main Lanes: {round(sum(west_times) / len(west_times), 2)} time steps")
    print(f"Left Turn Lane: {round(sum(west_left_turn_times) / len(west_left_turn_times), 2)} time steps\n")

def northWaitTimes():
    print("North Average Wait Time:")
    print(f"Main Lane: {round(sum(north_times) / len(north_times), 2)} time steps")
    print(f"Left Turn Lane: {round(sum(north_left_turn_times) / len(north_left_turn_times), 2)} time steps\n")

def southWaitTimes():
    print("South Average Wait Time:")
    print(f"Main Lane: {round(sum(south_times) / len(south_times), 2)} time steps")
    print(f"Left Turn Lane: {round(sum(south_left_turn_times) / len(south_left_turn_times), 2)} time steps\n")
    
def results_table(results_df): 
    """Output a DataFrame with the results of the simulation, save to file"""
    if results_df.empty:
        print("No results to display.")
        return
    
    # Select and reorder columns for display
    display_columns = ['avg_time', 'throughput', 'max_time', 'min_time',
                      'east_main_avg', 'east_left_avg', 'west_main_avg', 'west_left_avg',
                      'north_main_avg', 'north_left_avg', 'south_main_avg', 'south_left_avg']
    
    display_df = results_df[display_columns].copy()
    
    # Round numerical columns to 2 decimal places
    numerical_cols = ['avg_time', 'east_main_avg', 'east_left_avg', 'west_main_avg', 'west_left_avg',
                     'north_main_avg', 'north_left_avg', 'south_main_avg', 'south_left_avg']
    for col in numerical_cols:
        display_df[col] = display_df[col].round(2)
    
    # Print the table
    print("\n" + "="*150)
    print("TRAFFIC SIMULATION RESULTS")
    print("="*150)
    print(display_df.to_string(index=False))
    
    # Save to CSV file
    filename = "./traffic_simulation_results.csv"
    results_df.to_csv(filename, index=False)
    print(f"\nResults saved to: {filename}")
    
    # Print summary statistics
    print("\n" + "="*150)
    print("SUMMARY STATISTICS")
    print("="*150)
    print(f"Best Average Time: {display_df['avg_time'].min():.2f} time steps")
    print(f"Worst Average Time: {display_df['avg_time'].max():.2f} time steps")
    print(f"Best Throughput: {display_df['throughput'].max()} cars")
    print(f"Worst Throughput: {display_df['throughput'].min()} cars")

def reset_simulation_data():
    """Reset all simulation data for a new run"""
    global elapsed_times, east_times, east_left_turn_times, west_times, west_left_turn_times
    global north_times, north_left_turn_times, south_times, south_left_turn_times
    global Rlanes, Llanes, Uplanes, Downlanes, leftLanes
    
    # Reset timing data
    elapsed_times.clear()
    east_times.clear()
    east_left_turn_times.clear()
    west_times.clear()
    west_left_turn_times.clear()
    north_times.clear()
    north_left_turn_times.clear()
    south_times.clear()
    south_left_turn_times.clear()
    
    # Reset lanes
    # Left/Right lanes
    Rlanes = [] #Enter: 0, 1 | Exit: 2, 3
    Llanes = [] #Enter: 0, 1 | Exit: 2, 3
    for i in range(4):
        Rlanes.append([])
        Llanes.append([])
        for j in range(LANE_SIZE):
            Rlanes[i].append(0)
            Llanes[i].append(0)
    # Up/Down lanes
    Uplanes = [] #Enter: 0 | Exit: 1
    Downlanes = [] #Enter: 0 | Exit: 1
    for i in range(2):
        Uplanes.append([])
        Downlanes.append([])
        for j in range(LANE_SIZE):
            Uplanes[i].append(0)
            Downlanes[i].append(0)

    # Left turn lanes
    leftLanes = [] #0: right side, 1: up, 2: left, 3: down
    for i in range(4):
        leftLanes.append([])
        for j in range(left_lane_size):
            leftLanes[i].append(0)

    # Intersection
    intersection = []
    for _ in range(15): #3x5 grid with 15 indexes
        intersection.append(0)

def collect_results():
    """Collect current simulation results into a dictionary"""
    if not elapsed_times:
        return None
    
    return {
        'spawn_rate': rate_of_spawn,
        'left_lane_size': left_lane_size,
        'directed_left': directed_left,
        'spawn_affects_priority': spawn_affects_priority,
        'spawn_ped': spawn_ped,
        'avg_time': sum(elapsed_times) / len(elapsed_times),
        'throughput': len(elapsed_times),
        'max_time': max(elapsed_times),
        'min_time': min(elapsed_times),
        'east_main_avg': sum(east_times) / len(east_times) if east_times else 0,
        'east_left_avg': sum(east_left_turn_times) / len(east_left_turn_times) if east_left_turn_times else 0,
        'west_main_avg': sum(west_times) / len(west_times) if west_times else 0,
        'west_left_avg': sum(west_left_turn_times) / len(west_left_turn_times) if west_left_turn_times else 0,
        'north_main_avg': sum(north_times) / len(north_times) if north_times else 0,
        'north_left_avg': sum(north_left_turn_times) / len(north_left_turn_times) if north_left_turn_times else 0,
        'south_main_avg': sum(south_times) / len(south_times) if south_times else 0,
        'south_left_avg': sum(south_left_turn_times) / len(south_left_turn_times) if south_left_turn_times else 0
    }

def run_simulation():
    # Set a random seed for consistent results
    random_seed = 42
    random.seed(random_seed)
    
    time = 0
    tc = TrafficController()
    simulation_step_duration = 10000
    while (time < simulation_step_duration):
        tc.step()
        spawn(rate_of_spawn, tc)
        incrementTime()
        time += 1

    showTimes()
    eastWaitTimes()
    westWaitTimes()
    northWaitTimes()
    southWaitTimes()

def main():    
    # Create and run the GUI simulation
    if RENDER_GUI:
        get_user_inputs()
        reset_simulation_data()
        gui = SimulationGUI()
        gui.run()
    else:
        single_run = bool(int(input("Single run? (1 for yes, 0 for no): ")))
        if single_run:
            get_user_inputs()
            reset_simulation_data()
            run_simulation()
        else:
            # Number of runs per setting for averaging
            runs_per_setting = 100
            
            # Create DataFrame to store results
            results_list = []
            total_settings = 3 * 2 * 2 * 2 * 2  # 48 total combinations
            current_setting = 0
            
            for _rate_of_spawn in range(3):
                for _left_lane_size in range(2):
                    for _directed_left in range(2):
                        for _spawn_affects_priority in range(2):
                            for _spawn_ped in range(2):
                                current_setting += 1
                                print(f"\nRunning setting {current_setting}/{total_settings}")
                                print(f"Settings: Spawn Rate={spawn_rate[_rate_of_spawn]}, Left Lane Size={left_lane_size_options[_left_lane_size]}, "
                                      f"Directed Left={_directed_left}, Adaptive Control={_spawn_affects_priority}, "
                                      f"Pedestrians={ped_chance[_spawn_ped]}")
                                
                                # Set parameters for this setting
                                get_program_inputs(_rate_of_spawn, _left_lane_size, _directed_left, _spawn_affects_priority, _spawn_ped)
                                
                                # Store results from all runs for this setting
                                setting_results = []
                                
                                # Run multiple simulations for this setting
                                for run in range(runs_per_setting):
                                    if (run + 1) % 10 == 0:  # Progress update every 10 runs
                                        print(f"  Run {run + 1}/{runs_per_setting}")
                                    
                                    # Reseed random for each run
                                    random.seed(time.time())
                                    
                                    # Reset data for new run
                                    reset_simulation_data()

                                    # Run simulation
                                    time_var = 0
                                    tc = TrafficController()
                                    simulation_step_duration = 10000
                                    while (time_var < simulation_step_duration):
                                        tc.step()
                                        spawn(rate_of_spawn, tc)
                                        incrementTime()
                                        time_var += 1
                                    
                                    # Collect results from this run
                                    result = collect_results()
                                    if result:
                                        setting_results.append(result)
                                
                                # Calculate averages across all runs for this setting
                                if setting_results:
                                    avg_result = {
                                        'spawn_rate': setting_results[0]['spawn_rate'],
                                        'left_lane_size': setting_results[0]['left_lane_size'],
                                        'directed_left': setting_results[0]['directed_left'],
                                        'spawn_affects_priority': setting_results[0]['spawn_affects_priority'],
                                        'spawn_ped': setting_results[0]['spawn_ped'],
                                        'avg_time': sum(r['avg_time'] for r in setting_results) / len(setting_results),
                                        'throughput': sum(r['throughput'] for r in setting_results) / len(setting_results),
                                        'max_time': sum(r['max_time'] for r in setting_results) / len(setting_results),
                                        'min_time': sum(r['min_time'] for r in setting_results) / len(setting_results),
                                        'east_main_avg': sum(r['east_main_avg'] for r in setting_results) / len(setting_results),
                                        'east_left_avg': sum(r['east_left_avg'] for r in setting_results) / len(setting_results),
                                        'west_main_avg': sum(r['west_main_avg'] for r in setting_results) / len(setting_results),
                                        'west_left_avg': sum(r['west_left_avg'] for r in setting_results) / len(setting_results),
                                        'north_main_avg': sum(r['north_main_avg'] for r in setting_results) / len(setting_results),
                                        'north_left_avg': sum(r['north_left_avg'] for r in setting_results) / len(setting_results),
                                        'south_main_avg': sum(r['south_main_avg'] for r in setting_results) / len(setting_results),
                                        'south_left_avg': sum(r['south_left_avg'] for r in setting_results) / len(setting_results)
                                    }
                                    results_list.append(avg_result)
                                    
                                    print(f"  Completed {len(setting_results)} runs. Average time: {avg_result['avg_time']:.2f}, "
                                          f"Average throughput: {avg_result['throughput']:.1f}")
            
            # Create DataFrame and display results
            results_df = pd.DataFrame(results_list)
            results_table(results_df)
            
if __name__ == "__main__":
    main()