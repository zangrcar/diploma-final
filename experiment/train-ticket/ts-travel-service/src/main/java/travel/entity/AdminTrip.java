package travel.entity;

import lombok.Data;

/**
 * @author fdse
 */
@Data
public class AdminTrip {
    private Trip trip;
    @io.swagger.v3.oas.annotations.media.Schema(nullable = true, description = "null when the train type referenced by the trip does not exist")
    private TrainType trainType;
    private Route route;

    public AdminTrip(){
        //Default Constructor
    }

}
