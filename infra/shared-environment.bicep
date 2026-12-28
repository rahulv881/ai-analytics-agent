targetScope = 'resourceGroup'
param name string
param location string = resourceGroup().location
resource environment 'Microsoft.App/managedEnvironments@2025-01-01' = {
  name: name
  location: location
  tags: {
    project: 'ai-portfolio'
    environment: 'dev'
  }
  properties: {
    appLogsConfiguration: {
      destination: 'none'
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
  }
}
output environmentId string = environment.id
