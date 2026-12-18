package inside_payment.entity;

import lombok.AllArgsConstructor;
import lombok.Data;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
@io.swagger.v3.oas.annotations.media.Schema(description = "Internal payment request")
public class PaymentInfo {
    public PaymentInfo(){
        //Default Constructor
    }

    private String userId;
    private String orderId;
    private String tripId;
    private String price;

}
