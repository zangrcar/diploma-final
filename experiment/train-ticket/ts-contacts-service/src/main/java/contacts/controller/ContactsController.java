package contacts.controller;

import contacts.entity.*;
import edu.fudan.common.util.Response;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import contacts.service.ContactsService;

import java.util.List;
import java.util.UUID;

import static org.springframework.http.ResponseEntity.ok;

/**
 * @author fdse
 */
@RestController
@RequestMapping("api/v1/contactservice")
public class ContactsController {


    @Autowired
    private ContactsService contactsService;

    private static final Logger LOGGER = LoggerFactory.getLogger(ContactsController.class);

    @GetMapping(path = "/contacts/welcome")
    public String home() {
        return "Welcome to [ Contacts Service ] !";
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/contacts")
    public ResponseEntity<Response<List<Contacts>>> getAllContacts(@RequestHeader HttpHeaders headers) {
        ContactsController.LOGGER.info("[Contacts Service][Get All Contacts]");
        return ok(contactsService.getAllContacts(headers));
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/contacts")
    @ResponseStatus(HttpStatus.CREATED)
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Contacts>> createNewContacts(@javax.validation.Valid @RequestBody ContactsRequest request,
                                                      @RequestHeader HttpHeaders headers) {
        ContactsController.LOGGER.info("[ContactsService][VerifyLogin] Success");
        return new ResponseEntity<>(contactsService.create(request.toContacts(), headers), HttpStatus.CREATED);
    }

    @CrossOrigin(origins = "*")
    @PostMapping(path = "/contacts/admin")
    @ResponseStatus(HttpStatus.CREATED)
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Contacts>> createNewContactsAdmin(@javax.validation.Valid @RequestBody ContactsRequest request, @RequestHeader HttpHeaders headers) {
        Contacts aci = request.toContacts();
        aci.setId(UUID.randomUUID());
        ContactsController.LOGGER.info("[ContactsService][Create Contacts In Admin]");
        return new ResponseEntity<>(contactsService.createContacts(aci, headers), HttpStatus.CREATED);
    }


    @CrossOrigin(origins = "*")
    @DeleteMapping(path = "/contacts/{contactsId}")
    public ResponseEntity<Response<UUID>> deleteContacts(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String contactsId, @RequestHeader HttpHeaders headers) {
        return ok(contactsService.delete(UUID.fromString(contactsId), headers));
    }


    @CrossOrigin(origins = "*")
    @PutMapping(path = "/contacts")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<Contacts>> modifyContacts(@javax.validation.Valid @RequestBody ContactsRequest request, @RequestHeader HttpHeaders headers) {
        Contacts info = request.toContacts();
        ContactsController.LOGGER.info("[Contacts Service][Modify Contacts] ContactsId: {}", info.getId());
        return ok(contactsService.modify(info, headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/contacts/account/{accountId}")
    public ResponseEntity<Response<List<Contacts>>> findContactsByAccountId(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String accountId, @RequestHeader HttpHeaders headers) {
        ContactsController.LOGGER.info("[Contacts Service][Find Contacts By Account Id: {}", accountId);
        ContactsController.LOGGER.info("[ContactsService][VerifyLogin] Success");
        return ok(contactsService.findContactsByAccountId(UUID.fromString(accountId), headers));
    }

    @CrossOrigin(origins = "*")
    @GetMapping(path = "/contacts/{id}")
    public ResponseEntity<Response<Contacts>> getContactsByContactsId(@PathVariable @io.swagger.v3.oas.annotations.Parameter(description = "Parsed with java.util.UUID.fromString; canonical UUIDs are expected (Java 8 also tolerates some non-canonical forms such as 1-2-3-4-5). Unparseable values make the operation fail.", schema = @io.swagger.v3.oas.annotations.media.Schema(type = "string", format = "uuid")) String id, @RequestHeader HttpHeaders headers) {
        ContactsController.LOGGER.info("[ContactsService][Contacts Id Print] {}", id);
        ContactsController.LOGGER.info("[ContactsService][VerifyLogin] Success.");
        return ok(contactsService.findContactsById(UUID.fromString(id), headers));
    }



}
