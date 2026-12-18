package train.entity;

import lombok.Data;

/**
 * Request-only body of POST /trains (U1). Same JSON properties, Java types and defaults as {@link TrainType};
 * PUT /trains and all responses keep using TrainType without validation.
 */
@Data
@io.swagger.v3.oas.annotations.media.Schema(description = "Train type (create request)")
public class TrainTypeRequest {

    @javax.validation.constraints.NotNull
    @javax.validation.constraints.Size(min = 1)
    @io.swagger.v3.oas.annotations.media.Schema(description = "Train type id (MongoDB @Id), e.g. GaoTieOne")
    private String id;

    private int economyClass;

    private int confortClass;

    private int averageSpeed;

    public TrainTypeRequest() {
        //Default Constructor
    }

    public TrainType toTrainType() {
        return new TrainType(id, economyClass, confortClass, averageSpeed);
    }
}
