package order.entity;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;
import lombok.ToString;
import org.springframework.data.annotation.Id;
import org.springframework.data.mongodb.core.mapping.Document;
import java.util.Date;
import java.util.UUID;

/**
 * @author fdse
 */
@Data
@Document(collection = "orders")
@ToString
@JsonIgnoreProperties(ignoreUnknown = true)
public class Order {

    @Id
    private UUID id;

    @io.swagger.v3.oas.annotations.media.Schema(description = "Defaults to the current time when absent. Serialized as epoch milliseconds; ISO-8601 strings are also accepted on input.")
    private Date boughtDate;


    @io.swagger.v3.oas.annotations.media.Schema(description = "Defaults to 123456789 ms when absent. Serialized as epoch milliseconds; ISO-8601 strings are also accepted on input.")
    private Date travelDate;


    @io.swagger.v3.oas.annotations.media.Schema(description = "Serialized as epoch milliseconds; on input ISO-8601 date/time strings (e.g. 2030-01-15 or 2030-01-15T08:00:00.000+0000) are also accepted.")
    private Date travelTime;

    /**
     * Which Account Bought it
     */
    private UUID accountId;

    /**
     * Tickets bought for whom....
     */
    private String contactsName;

    private int documentType;

    private String contactsDocumentNumber;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "G1235")
    private String trainNumber;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "5")
    private int coachNumber;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "2")
    private int seatClass;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "1")
    private String seatNumber;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "shanghai")
    private String from;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "taiyuan")
    private String to;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "1")
    private int status;

    @io.swagger.v3.oas.annotations.media.Schema(defaultValue = "0.0")
    private String price;



    public Order(){
        boughtDate = new Date(System.currentTimeMillis());
        travelDate = new Date(123456789);
        trainNumber = "G1235";
        coachNumber = 5;
        seatClass = SeatClass.FIRSTCLASS.getCode();
        seatNumber = "1";
        from = "shanghai";
        to = "taiyuan";
        status = OrderStatus.PAID.getCode();
        price = "0.0";
    }

    @Override
    public boolean equals(Object obj) {
        if (this == obj) {
            return true;
        }
        if (obj == null) {
            return false;
        }
        if (getClass() != obj.getClass()) {
            return false;
        }
        Order other = (Order) obj;
        return boughtDate.equals(other.getBoughtDate())
                && travelDate.equals(other.getTravelDate())
                && travelTime.equals(other.getTravelTime())
                && accountId .equals( other.getAccountId() )
                && contactsName.equals(other.getContactsName())
                && contactsDocumentNumber.equals(other.getContactsDocumentNumber())
                && documentType == other.getDocumentType()
                && trainNumber.equals(other.getTrainNumber())
                && coachNumber == other.getCoachNumber()
                && seatClass == other.getSeatClass()
                && seatNumber .equals(other.getSeatNumber())
                && from.equals(other.getFrom())
                && to.equals(other.getTo())
                && status == other.getStatus()
                && price.equals(other.price);
    }

    @Override
    public int hashCode() {
        int result = 17;
        result = 31 * result + (id == null ? 0 : id.hashCode());
        return result;
    }

    public void setTravelDate(int year,int month,int day){
        Date date = new Date(year,month,day,0,0,0); //NOSONAR
        this.travelDate = date;
    }

}
