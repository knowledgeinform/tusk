# Database Selection and Tools

## Needs
1. Way to cache timeseries datapoints for frontend to query:
   1. goal is to have a persistent GUI (Don't lose info when you close webpage)
   2. Possibly delete data after a given amount of time?
   3. Easily query data efficiently in the future
2. Track what devices are active and used for later reference: 
   1. Collections should be named using the device family, device alias, and some unique id like a serial number or address (e.g. TEC_T1_A5693G62)
      1. Fields that will be used as a part of queries should be given an index (e.g. Timestamp) to increase the speed of queries. 
   2. Each *Tusk Node* should have a collection with documents to track the history of used devices and their collection names:
      1. Each device should have an embedded document including:
         1. first_used: Timestamp
         2. last_used: Timestamp
         3. collection_name: Str (e.g. TEC_T1_A5693G62)
      2. Each embedded document should update every register_devices() call and every hour using a Cron Job from the **async_cron** package. 
      3. On each update, any new devices should be added to the document and the last_used field should be updated to the current timestamp. 
3. Tracking Nodes:
   1. Each *Tusk Node* should also have a collection that tracks timestamps of whenever a macro is called:
      1. Each macro_num is given a document in the collection where the latest call timestamp is appended. 
      2. A seperate collection is used to track the overall macro info of the node. 
   2. Finally, a collection is used to track all active nodes and regularly update their alive status.
      1. Should include list of all long-term tasks running (all the get_status tasks for each hardware unit) 


## Selection 

1. **Database:** MongoDB
2. **Python Driver:** ODMantic


# Database Architecture

```plantuml
@startuml
left to right direction


node TuskNode_1 
node TuskNode_2
node TuskNode_3

node TuskScheduler

TuskNode_1 <-- TuskScheduler
TuskNode_2 <-- TuskScheduler
TuskNode_3 <-- TuskScheduler

database MongoDB

TuskScheduler --> MongoDB

node TuskData

node TuskFrontend

rectangle webpage
actor user


MongoDB <-- TuskData
TuskFrontend <-- webpage
webpage <-- user

TuskScheduler <-- TuskFrontend
TuskData <-- TuskFrontend
@enduml
```

## Database Organization

```plantuml
@startuml
' left to right direction
skinparam linetype ortho

skinparam note{
    backgroundColor<<Purpose>> Pink
}

!function $purpose($bgcolor)
!return "<back:"+$bgcolor+"><size:15><b><font:monospaced>"
!endfunction

!define primary_key(x) <b><color:#b8861b><&key></color> x</b>
!define foreign_key(x) <color:#aaaaaa><&key></color> x
!define field(x) <color:#efefe><&media-record></color> x
!define field_embed(x) <b><color:#b77f2e><&media-record></color> x</b> 
!define collection(x) entity x << (C, white) >> <<collection>>
!define timeseries_collection(x) entity x << (C, brown) >> <<timeseries collection>>
!define metadata(x) entity x << (D, green) >> <<embedded document>>
!define document(x) entity x << (D, gray) >> <<embedded document>>


timeseries_collection( Device_Alias_ID) {
   primary_key( timestamp ): TIMESTAMP
   field_embed( metadata ): NODE_METADATA
   field( data ): JSON

   --
   <i><b><u>EX:</u></b></i>
   primary_key( timestamp ): <i>"2022-09-27T18:00:00.000"</i>
   field_embed( metadata ): <i>NODE_METADATA</i>
   field( data ): <i>{"max_temp": 105}</i>
}
note as N_DAI
   $purpose(pink)Device Status Timeseries.

   Exists for <b>every device</b> to store data.
   Differentiate by Device_Alias_ID
   collection name: <i>TEC_T1_A5G63RTV0</i>
end note

Device_Alias_ID . N_DAI




collection( Tusk_Node_[ID] ) {
   field( node_id ): INT
   field( node_name ): STR
   primary_key( device_family ): STR
   field( device_family_sub ): OPTIONAL[STR]
   field_embed( devices ): <i>DEVICE_HIST_EMBED</i>

   --
   <i><b><u>EX:</u></b></i>
   field( node_id ): 1
   field( node_name ): "Sample Processing #1"
   primary_key( device_family ): "uprocess"
   field( device_family_sub ): "valve_manifold"
   field_embed( device ): <i>DEVICE_HIST_EMBED</i>
}
note right of  Tusk_Node_[ID]
   $purpose(pink)Node Device History
   
   Exists for <b>every Tusk Node</b> to store device list.
   Differentiate collection by Tusk_Node_ID
   collection name: <i>TEC_Node_1</i>

   Differentiate between documents using the
   device_alias_id embedded in the device field.
end note



document( DEVICE_HIST_EMBED ) {
   primary_key( device_alias_id ): STR
   field( first_used ): STR
   field( last_used ): STR
   field( device_config ): JSON
   --
   <i><b><u>EX:</u></b></i>
   primary_key( device_alias_id ): <i>"UPROCESS_VALVE_MANIFOLD_M1_10"</i>
   field( first_used ): <i>"2022-09-27T18:00:00.000"</i>
   field( last_used ): <i>"2023-11-07T18:00:00.000"</i>
   field( device_config ): <i>{"max_temp": 105}</i>
}

note as N_ID_Sel
   $purpose(pink)Unique ID Selection

   <b>Software will search for id from known list:</b>
      ip_addr, serial_num, addr <u>(in priority)</u>

   If no identifier is found, a unique id is
   generated by calculating the hash of the config
   object of the device. This is done by converting
   to a dict, sorting, converting to str [__repr__()], and finally
   taking the hash of the str. 
end note

DEVICE_HIST_EMBED .. N_ID_Sel


metadata( NODE_METADATA ) {
   primary_key( module_id ): INT
   field( module_name ): STR
   field( ip_addr ): STR
   field( ip_port ): INT
   field( module_config_file ): STR
   field( description ): STR
   --
   <i><b><u>EX:</u></b></i>
   primary_key( module_id ): <i>1</i>
   field( module_name ): <i>"Sample Processing #1"</i>
   field( ip_addr ): <i>"172.0.0.1"</i>
   field( ip_port ): <i>8001</i>
   field( module_config_file ): <i>"module_test_run_4_9_24.toml"</i>
   field( description ): <i>"This is a test!"</i>
}

document( SERVICE_STATUS ) {
   primary_key( service_name ): STR
   field( service_state ): ENUM["ACTIVE","ERROR","INACTIVE"]
   field( service_error ): OPTIONAL[STR]
   field( curr_task_list ): LIST[STR]
   field( err_task_list ): LIST[STR]
   field( misc_data ): OPTIONAL[JSON]
   --
   <i><b><u>EX:</u></b></i>
   primary_key( service_name ): <i>"uprocess"</i>
   field( service_state ): <i>"ACTIVE"</i>
   field( service_error ): <i>null</i>
   field( curr_task_list ): <i>["service_timestamp_keepalive"]</i>
   field( err_task_list ): <i>[]</i>
   field( misc_data ): <i>{"valve_manifold":{"state":True}}</i>
}



timeseries_collection( Tusk_Nodes_Service_Status_[ID] ) {
   primary_key( timestamp ): TIMESTAMP
   field_embed( metadata ): NODE_METADATA
   field_embed( services ): LIST[SERVICE_STATUS]
}
note right of Tusk_Nodes_Service_Status_[ID]
   $purpose(pink)Timeseries Service Status

   Tracks the status of services to display
   for user and to use as a debugging tool. 
   Especially useful when managing many
   nodes with many devices. 
end note


collection( Tusk_Node_List ) {
   primary_key( module_id ): INT
   field( module_name ): STR
   field( ip_addr ): STR
   field( ip_port ): INT
   field( module_config_file ): STR
   field( description ): STR
   field( devices ): {DEVICE_FAMILY: LIST[DEVICE_ALIAS_ID]}
   field( timestamp ): TIMESTAMP
   --
   <i><b><u>EX:</u></b></i>
   primary_key( module_id ): <i>1</i>
   field( module_name ): <i>"Sample Processing #1"</i>
   field( ip_addr ): <i>"192.168.1.1"</i>
   field( ip_port ): <i>8110</i>
   field( module_config_file ): <i>"config_test.toml"</i>
   field( description ): <i>"Sample processing module #1."</i>
   field( devices ): <i>{"uprocess": ["uprocess_valve_manifold_M1_10"]}</i>
   field( timestamp ): <i>"2022-09-27T18:00:00.000"</i>
}
note right of Tusk_Node_List
   $purpose(pink)Node Instance List

   Tracks the status of services to display
   for user and to use as a debugging tool. 
   Especially useful when managing many
   nodes with many devices. 
end note




"Tusk_Nodes_Service_Status_[ID]" ||--|| NODE_METADATA
"Tusk_Nodes_Service_Status_[ID]" ||--|{ SERVICE_STATUS



"Tusk_Node_[ID]" ||--|{ DEVICE_HIST_EMBED


Device_Alias_ID ||--|| DEVICE_HIST_EMBED

Device_Alias_ID ||--|{ NODE_METADATA



Tusk_Node_List ||--|{ "Tusk_Node_[ID]"

Tusk_Node_List ||--|{ "Tusk_Nodes_Service_Status_[ID]"







@enduml
```
