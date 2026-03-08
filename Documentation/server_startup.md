# How to Start Software

## Starting Servers:
1. Open windows terminal in Administrator mode, click yes if prompted. 
   
   ![Windows Terminal Icon](image-1.png)

2. Navigate to the following directory if not already there: `C:\dev\tusk-software\`:
   
    ```
    cd \
    cd .\dev\tusk-software\
    ```
3. Start the Tusk Scheduler server:
   1. `poetry run python .\tusk_scheduler\src\main.py`
   2. Open the auto-generated GUI in a browser: http://localhost:8000/docs#/
4. Start the Tusk Node servers:
   1. Open another tab in the windows terminal and repeat **Step #2**.
   2. Select the **ip_port** to run the Tusk Node and verify it is not used by anoher Tusk Node and matches the configuration files (e.g. 8001, 1573, *NOT 443 or 80*).
   3. Parameters:
      1. -t => **optional**, to activate test mode (no hardware)
      2. --port <port_name> => **required**, to specify port num
   4. Run the server in normal mode:
      1. `poetry run python .\tusk_node\src\main.py --port <port_num>`
      2. `poetry run python .\tusk_node\src\main.py --port 8001`
   5. Run the server in test mode (no hardware required, used for software testing and validating macros):
      1. `poetry run python .\tusk_node\src\main.py -t --port <port_num>`
      2. Node 1: `poetry run python .\tusk_node\src\main.py -t --port 8001`
   6. Repeat **Steps 4.1-4.5** for each Tusk Node.


## Uploading Configs:
1. Master config files stored on gitlab are located at the following path: `~\tusk_software\config_master\`
2. Click on **/api/config/clear_saved** and click the **Try it out** button.
3. Upload system config:
   1. Click on **/api/config/upload_system_files** and click the **Try it out** button.
   
   ![alt text](images/server_startup/image-2.png)

   2. Click on the **Choose File** button and browse for the system config file, then click the **Execute button**.
   
   ![alt text](images/server_startup/image-4.png)



## NOT CHANGING CONFIG FILES:
1. Click on **/api/config/load_all_saved** and **execute** 
2. Click on **/api/session/load_system_settings** and click **try it out**
   1. Input file_name in bar: e.g. `system_test_run_4_9_24.toml`
   2. Click on **execute**
3. Click on **/api/session/register_devices** and **execute**
4. open a new chrome tab and navigate to the following url: http://localhost:8000/api/session/status
   1. Note -  on other machines connected to the network you can access this page using the device name instead of localhost: http://DILWOTD1-WL3:8000/api/session/status
   2. Setup page refresh every second
   
   ![alt text](images/server_startup/image-5.png)
   