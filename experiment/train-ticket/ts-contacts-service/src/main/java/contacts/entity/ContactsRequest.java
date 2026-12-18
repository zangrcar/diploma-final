package contacts.entity;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

import java.util.UUID;

/**
 * Request-only body of POST /contacts, POST /contacts/admin and PUT /contacts. Same JSON properties, Java types
 * and defaults as {@link Contacts}; validation stays out of the shared persistence/response entity.
 */
@Data
@JsonIgnoreProperties(ignoreUnknown = true)
@io.swagger.v3.oas.annotations.media.Schema(description = "Passenger contact information (request)")
public class ContactsRequest {

    private UUID id;

    private UUID accountId;

    @javax.validation.constraints.NotNull
    @javax.validation.constraints.Size(min = 1)
    private String name;

    @javax.validation.constraints.Min(0)
    @javax.validation.constraints.Max(3)
    @io.swagger.v3.oas.annotations.media.Schema(allowableValues = {"0", "1", "2", "3"}, defaultValue = "0",
            description = "DocumentType: 0 = none, 1 = ID card, 2 = passport, 3 = other")
    private int documentType;

    private String documentNumber;

    private String phoneNumber;

    public ContactsRequest() {
        //Default Constructor
    }

    public Contacts toContacts() {
        Contacts c = new Contacts();
        c.setId(id);
        c.setAccountId(accountId);
        c.setName(name);
        c.setDocumentType(documentType);
        c.setDocumentNumber(documentNumber);
        c.setPhoneNumber(phoneNumber);
        return c;
    }
}
