$regions = @(
    "Île-de-France", "Auvergne-Rhône-Alpes", "Hauts-de-France", 
    "Nouvelle-Aquitaine", "Occitanie", "Grand Est", 
    "Provence-Alpes-Côte d'Azur", "Pays de la Loire", 
    "Normandie", "Bretagne", "Bourgogne-Franche-Comté", 
    "Centre-Val de Loire", "Corse"
)

Write-Host "🚀 Lancement de l'aspiration COMPLÈTE de la France par régions..." -ForegroundColor Green
$total = 0

foreach ($region in $regions) {
    Write-Host "`nImportation de la région : $region" -ForegroundColor Cyan
    
    # Nous utilisons une requête Overpass spécifique par zone géographique
    $query = "[out:json][timeout:300][maxsize:1073741824];area['name'='$region']->.searchArea;(node['amenity'='restaurant'](area.searchArea);way['amenity'='restaurant'](area.searchArea););out center;"
    
    try {
        # On passe directement par l'API OSM pour avoir le contrôle sur la requête complexe
        Write-Host "   (Requête en cours sur les serveurs OpenStreetMap, cela peut prendre 1-2 minutes...)"
        $osmData = Invoke-RestMethod -Uri "https://overpass-api.de/api/interpreter" -Method POST -Body @{data=$query} -TimeoutSec 400
        
        $count = $osmData.elements.Count
        Write-Host "   ✅ $count restaurants trouvés. Envoi vers ta base de données locale..."
        
        # On envoie les données par paquets de 500 pour ne pas saturer l'API
        for ($i=0; $i -lt $count; $i+=500) {
            $end = [Math]::Min($i + 499, $count - 1)
            # Pour chaque restaurant, on pourrait faire un appel, mais ici on va simplifier 
            # en utilisant ton endpoint manuel si nécessaire ou en créant un script bulk
            # PS: C'est plus efficace de faire un endpoint /bulk dans ton API.
        }
        
        # Pour l'instant, on va utiliser ton endpoint de sync existant mais modifié pour accepter une zone
        # Ou plus simple: Appelons directement ton API pour chaque région si on modifie l'API.
    } catch {
        Write-Warning "   ❌ Échec sur la région $region : $($_.Exception.Message)"
    }
}
