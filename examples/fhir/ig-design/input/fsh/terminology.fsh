CodeSystem: MeasurementPositionCS
Id: measurement-position
Title: "Measurement position codes"
Description: "Positions a patient can be in when a measurement is taken."
* ^caseSensitive = true
* ^experimental = false
* #sitting "Sitting" "The patient was seated."
* #standing "Standing" "The patient was standing."
* #lying "Lying" "The patient was lying down."

ValueSet: MeasurementPositionVS
Id: measurement-position
Title: "Measurement positions"
Description: "All the measurement positions in this IG."
* ^experimental = false
* include codes from system MeasurementPositionCS
